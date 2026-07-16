"""Wizard step orchestrator."""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from ..installer.pfmp_installer import PFMPInstallerDriver
from ..providers.images import ImageTransfer
from .jobs import JobManager
from .models import (
    AdditionalVMType,
    DeploymentConfiguration,
    DeploymentStep,
    Job,
    JobStatus,
    WizardState,
)
from .saveload import save_per_step_config, save_unified_config
from .validation import validate_configuration


STEP_ORDER = [
    DeploymentStep.ENVIRONMENT,
    DeploymentStep.EPS_PROJECT,
    DeploymentStep.INSTALLER,
    DeploymentStep.MVMS,
    DeploymentStep.PFMP,
    DeploymentStep.ADDITIONAL_VMS,
]


class Orchestrator:
    """Coordinates the wizard's step-by-step Configure/Deploy flow."""

    def __init__(
        self,
        state: WizardState | None = None,
        save_dir: Path | None = None,
        job_manager: JobManager | None = None,
    ):
        self.state = state or WizardState()
        self.save_dir = save_dir or Path("save_files")
        self.job_manager = job_manager or JobManager()
        self._providers: dict = {}

    def register_provider(self, environment: str, provider):
        """Register a hypervisor provider for an environment."""
        self._providers[environment] = provider

    def get_provider(self):
        env = self.state.config.environment.value
        return self._providers.get(env)

    def validate_current_config(self):
        """Validate the current configuration and update state."""
        result = validate_configuration(self.state.config)
        return result

    def update_step_status(self, step: DeploymentStep, status: str):
        """Update a step's status string (e.g. 'configured', 'deployed', 'failed')."""
        self.state.step_status[step.value] = status

    def unlock_all_steps(self):
        """Unlock all steps for retry."""
        self.state.unlocked_steps = [step.value for step in STEP_ORDER]

    def save_step_config(self, step: DeploymentStep) -> Path:
        """Save the current configuration for a single step."""
        return save_per_step_config(self.state.config, step, self.save_dir)

    def save_full_config(self) -> Path:
        """Save a unified configuration."""
        return save_unified_config(self.state.config, self.save_dir)

    def deploy_installer(self, job: Job):
        """Deploy the installer VM."""
        provider = self.get_provider()
        if provider is None:
            raise RuntimeError(f"No provider registered for {self.state.config.environment.value}")
        provider.deploy_installer(job, self.state.config)

    def deploy_mvms(self, job: Job):
        """Deploy the three MVMs."""
        provider = self.get_provider()
        if provider is None:
            raise RuntimeError(f"No provider registered for {self.state.config.environment.value}")
        provider.deploy_mvms(job, self.state.config)

    def deploy_pfmp(self, job: Job):
        """Deploy PFMP across the MVMs."""
        provider = self.get_provider()
        if provider is None:
            raise RuntimeError(f"No provider registered for {self.state.config.environment.value}")
        provider.deploy_pfmp(job, self.state.config)

    def deploy_additional_vm(self, job: Job, vm_type: AdditionalVMType):
        """Deploy an additional VM of a given type."""
        provider = self.get_provider()
        if provider is None:
            raise RuntimeError(f"No provider registered for {self.state.config.environment.value}")
        provider.deploy_additional_vm(job, self.state.config, vm_type)

    def transfer_installer_image(self, job: Job) -> str:
        """Validate and copy the installer VM image to the target."""
        source = self.state.config.installer.image_path
        # In a real provider the target path is provider-specific; this is a placeholder.
        target = f"/tmp/{Path(source).name}"
        transfer = ImageTransfer(source, target)
        return transfer.copy(job)

    def run_pfmp_installer(self, job: Job):
        """Run the PFMP installer on the installer VM via SSH."""
        installer = self.state.config.installer
        if not installer.management.ip_address:
            raise RuntimeError("Installer VM IP is required to run the installer")
        driver = PFMPInstallerDriver(
            host=installer.management.ip_address,
            username="root",
            password=installer.root_password,
        )
        try:
            driver.run_installer(self.state.config, job)
        finally:
            driver.close()

    def _deploy_plan(self, step: DeploymentStep, extra: dict[str, Any] | None = None):
        """Return (job_name, fn) for a deploy step; shared by async and sync runners."""
        if step == DeploymentStep.INSTALLER:
            return "Deploy Installer VM", self.deploy_installer
        if step == DeploymentStep.MVMS:
            return "Deploy MVMs", self.deploy_mvms
        if step == DeploymentStep.PFMP:
            return "Deploy PFMP", self.deploy_pfmp
        if step == DeploymentStep.ADDITIONAL_VMS:
            vm_type = (
                AdditionalVMType(extra.get("vm_type", "jump_server"))
                if extra
                else AdditionalVMType.JUMP_SERVER
            )
            return f"Deploy {vm_type.value}", (lambda j: self.deploy_additional_vm(j, vm_type))
        raise ValueError(f"No deploy operation for step {step}")

    def start_deploy_job(self, step: DeploymentStep, extra: dict[str, Any] | None = None) -> Job:
        """Start an async deploy job for a step."""
        name, fn = self._deploy_plan(step, extra)
        job = self.job_manager.create_job(name, step)
        self.job_manager.run_job(job.id, fn)
        self.state.current_job_id = job.id
        return job

    def run_deploy_sync(
        self,
        step: DeploymentStep,
        extra: dict[str, Any] | None = None,
        on_log=None,
    ) -> Job:
        """Run a deploy step synchronously (blocking). Used by the CLI."""
        name, fn = self._deploy_plan(step, extra)
        job = self.job_manager.create_job(name, step)
        self.state.current_job_id = job.id
        return self.job_manager.run_job_sync(job.id, fn, on_log=on_log)

    def remove_kvm_config(self, job: Job):
        """Remove the KVM configuration from the provider."""
        provider = self.get_provider()
        if provider is None:
            raise RuntimeError(f"No provider registered for {self.state.config.environment.value}")
        if not hasattr(provider, "remove_kvm_config"):
            raise RuntimeError("Selected provider does not support Remove KVM Configuration")
        provider.remove_kvm_config(job, self.state.config)

    def clear_all_jobs(self):
        """Clear the job queue."""
        self.job_manager.clear_all_jobs()
