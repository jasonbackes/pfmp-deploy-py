"""Async job manager for deployment operations."""

from __future__ import annotations

import datetime
import threading
import time
import uuid
from typing import Any, Callable

from .models import DeploymentStep, Job, JobStatus


class _StreamingLog(list):
    """A list that invokes a callback whenever a line is appended.

    Used to stream job log output in real time to a CLI or socket while still
    behaving like the plain ``list`` that ``Job.log`` normally is.
    """

    def __init__(self, existing: list, on_append: Callable[[str], None]):
        super().__init__(existing)
        self._on_append = on_append

    def append(self, item: str) -> None:  # type: ignore[override]
        super().append(item)
        self._on_append(item)


class JobManager:
    """In-memory job manager with background worker threads."""

    def __init__(self, on_status: Callable[[str, JobStatus], None] | None = None):
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self.on_status = on_status

    def create_job(self, name: str, step: DeploymentStep) -> Job:
        """Create and register a new job."""
        job = Job(
            id=str(uuid.uuid4())[:8],
            name=name,
            step=step,
            status=JobStatus.QUEUED,
            created_at=datetime.datetime.now().isoformat(),
            updated_at=datetime.datetime.now().isoformat(),
        )
        with self._lock:
            self._jobs[job.id] = job
        return job

    def get_job(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self) -> list[Job]:
        with self._lock:
            return list(self._jobs.values())

    def clear_all_jobs(self):
        with self._lock:
            self._jobs.clear()

    def append_log(self, job_id: str, message: str):
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.log.append(message)
            job.updated_at = datetime.datetime.now().isoformat()

    def set_status(self, job_id: str, status: JobStatus, message: str = ""):
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.status = status
            if message:
                job.message = message
            job.updated_at = datetime.datetime.now().isoformat()
        if self.on_status is not None:
            try:
                self.on_status(job_id, status)
            except Exception:
                pass

    def set_result(self, job_id: str, result: dict[str, Any]):
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            job.result = result
            job.updated_at = datetime.datetime.now().isoformat()

    def _execute(self, job_id: str, fn: Callable[[Job], None], on_log: Callable[[str], None] | None = None):
        """Run a job function inline, updating status and logs.

        When ``on_log`` is provided the job's log list is wrapped so that every
        append (from the manager or a provider) is streamed in real time.
        """
        job = self.get_job(job_id)
        if job is None:
            return

        if on_log is not None:
            job.log = _StreamingLog(job.log, on_log)

        try:
            self.set_status(job_id, JobStatus.RUNNING)
            job.log.append(f"Job '{job.name}' started")
            fn(job)
            self.set_status(job_id, JobStatus.SUCCEEDED, message="Completed")
            job.log.append("Job completed successfully")
        except Exception as exc:  # noqa: BLE001
            self.set_status(job_id, JobStatus.FAILED, message=str(exc))
            job.log.append(f"FAILED: {exc}")

    def run_job(self, job_id: str, fn: Callable[[Job], None]):
        """Run a job function in a background thread."""
        if self.get_job(job_id) is None:
            return
        thread = threading.Thread(target=self._execute, args=(job_id, fn), daemon=True)
        thread.start()

    def run_job_sync(
        self, job_id: str, fn: Callable[[Job], None], on_log: Callable[[str], None] | None = None
    ) -> Job | None:
        """Run a job function inline (blocking) and return the finished job.

        Useful for CLI/CI where a synchronous result and exit code are needed.
        """
        self._execute(job_id, fn, on_log=on_log)
        return self.get_job(job_id)

    def cancel_job(self, job_id: str) -> bool:
        job = self.get_job(job_id)
        if job is None:
            return False
        if job.status in {JobStatus.RUNNING, JobStatus.QUEUED}:
            self.set_status(job_id, JobStatus.CANCELLED, message="Cancelled by user")
            return True
        return False
