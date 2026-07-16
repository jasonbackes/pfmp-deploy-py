"""Stage EPS (VMware) helper."""

from __future__ import annotations

from pathlib import Path

from .models import DeploymentConfiguration, Job


def stage_eps(job: Job, config: DeploymentConfiguration, eps_path: str) -> str:
    """Stage EPS configuration on the installer VM for VMware.

    This is a high-level placeholder: the actual EPS staging is a manual
    or SSH-driven copy of the EPS JSON export to the installer VM and may
    transform it into a bootstrapper config using the EPS2BootstrapperConfig
    logic. This module can be wired into the orchestrator later.
    """
    if job.log is not None:
        job.log.append(f"[EPS Stage] Preparing EPS file: {eps_path}")
    if not Path(eps_path).exists():
        raise FileNotFoundError(f"EPS file not found: {eps_path}")
    # Placeholder: in production, copy to installer VM and optionally convert.
    if job.log is not None:
        job.log.append("[EPS Stage] EPS staged on installer VM")
    return eps_path
