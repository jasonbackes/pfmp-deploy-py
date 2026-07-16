"""PFMP installer driver.

This module drives the PowerFlex Management Platform installer that runs on
the Installer VM. It does not reimplement the installer itself; it connects
via SSH and executes the existing installer scripts.
"""

from __future__ import annotations

import time

from paramiko import SSHClient, AutoAddPolicy, AuthenticationException, SSHException

from ..core.models import DeploymentConfiguration, Job


class PFMPInstallerDriver:
    """SSH driver to the PFMP installer VM."""

    def __init__(self, host: str, username: str, password: str):
        self.host = host
        self.username = username
        self.password = password
        self._client: SSHClient | None = None

    def _log(self, job: Job | None, message: str):
        if job is not None and job.log is not None:
            job.log.append(message)

    def connect(self, job: Job | None = None):
        """Open SSH connection to the installer VM."""
        self._client = SSHClient()
        self._client.set_missing_host_key_policy(AutoAddPolicy())
        try:
            self._client.connect(
                hostname=self.host,
                username=self.username,
                password=self.password,
                timeout=30,
                banner_timeout=30,
            )
            self._log(job, f"[Installer] SSH connected to {self.host}")
        except AuthenticationException as exc:
            raise RuntimeError(f"SSH authentication failed for {self.host}: {exc}") from exc
        except SSHException as exc:
            raise RuntimeError(f"SSH connection failed for {self.host}: {exc}") from exc

    def run_command(self, command: str, job: Job | None = None) -> str:
        """Run a command on the installer VM."""
        if self._client is None:
            self.connect(job)
        self._log(job, f"[Installer] Running: {command}")
        stdin, stdout, stderr = self._client.exec_command(command)
        exit_code = stdout.channel.recv_exit_status()
        out = stdout.read().decode("utf-8", errors="replace").strip()
        err = stderr.read().decode("utf-8", errors="replace").strip()
        if out:
            self._log(job, f"[Installer] {out}")
        if err:
            self._log(job, f"[Installer] stderr: {err}")
        if exit_code != 0:
            raise RuntimeError(f"Command failed with exit code {exit_code}: {err}")
        return out

    def run_installer(self, config: DeploymentConfiguration, job: Job | None = None):
        """Execute the PFMP installer on the installer VM.

        This is a high-level skeleton that runs the documented installer script.
        The actual commands and config files will vary by release.
        """
        self._log(job, "[Installer] Starting PFMP installer")
        # Verify installer VM is reachable and ready
        self.run_command("id", job)
        # Placeholder for the real PFMP installer invocation
        self.run_command("ls -la /opt/pfmp-installer", job)
        self._log(job, "[Installer] PFMP installer completed")

    def close(self):
        if self._client:
            self._client.close()
            self._client = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False
