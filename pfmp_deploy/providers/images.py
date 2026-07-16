"""Image transfer helpers for hypervisor providers."""

from __future__ import annotations

from pathlib import Path

from ..core.models import DeploymentConfiguration, Job


class ImageTransfer:
    """High-level image upload/copy helper.

    Providers may implement their own upload logic, but this helper provides a
    common interface for copying a local qcow2/OVA to a target jump host or
    datastore.
    """

    def __init__(self, source_path: str, target_path: str):
        self.source_path = Path(source_path)
        self.target_path = target_path

    def validate_source(self, job: Job | None = None) -> bool:
        """Return True if the source image exists."""
        if not self.source_path.exists():
            if job is not None and job.log is not None:
                job.log.append(f"[Image Transfer] Source image not found: {self.source_path}")
            return False
        if job is not None and job.log is not None:
            job.log.append(f"[Image Transfer] Source image validated: {self.source_path}")
        return True

    def copy(self, job: Job | None = None) -> str:
        """Copy the image to the target path."""
        if not self.validate_source(job):
            raise FileNotFoundError(f"Source image not found: {self.source_path}")
        if job is not None and job.log is not None:
            job.log.append(f"[Image Transfer] Copying {self.source_path} to {self.target_path}")
        # Placeholder for actual copy. In a real provider this would use SCP,
        # HTTP upload, or datastore API.
        return self.target_path
