"""Abstract hypervisor provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..core.models import AdditionalVMType, DeploymentConfiguration, Job


class HypervisorProvider(ABC):
    """Abstract base class for hypervisor providers."""

    name: str = ""
    supports_cloudlink: bool = False
    supports_stage_eps: bool = False

    @abstractmethod
    def precheck(self, job: Job, config: DeploymentConfiguration):
        """Run pre-deployment checks."""

    @abstractmethod
    def upload_image(self, job: Job, config: DeploymentConfiguration, image_path: str) -> str:
        """Upload/copy image from jump host to target and return target path/id."""

    @abstractmethod
    def deploy_installer(self, job: Job, config: DeploymentConfiguration):
        """Deploy the installer VM."""

    @abstractmethod
    def deploy_mvms(self, job: Job, config: DeploymentConfiguration):
        """Deploy the three MVMs."""

    @abstractmethod
    def deploy_pfmp(self, job: Job, config: DeploymentConfiguration):
        """Deploy PFMP across the MVMs."""

    @abstractmethod
    def deploy_additional_vm(
        self, job: Job, config: DeploymentConfiguration, vm_type: AdditionalVMType
    ):
        """Deploy an additional VM."""

    @abstractmethod
    def cleanup(self, job: Job, config: DeploymentConfiguration, save_file_path: str):
        """Remove previously deployed resources (KVM-style or per-provider)."""

    def _log(self, job: Job, message: str):
        """Append log to job via job manager if available."""
        if job.log is not None:
            job.log.append(message)


class DemoProvider(HypervisorProvider):
    """Demo provider that simulates deployments without any real infrastructure."""

    name = "demo"
    supports_cloudlink = True
    supports_stage_eps = True

    def precheck(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[DEMO] Running pre-checks")
        self._log(job, "[DEMO] Pre-checks passed")

    def upload_image(self, job: Job, config: DeploymentConfiguration, image_path: str) -> str:
        self._log(job, f"[DEMO] Image uploaded from {image_path}")
        return "/demo/storage/image"

    def deploy_installer(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[DEMO] Deploying installer VM {config.installer.name}")
        # Simulate work
        import time

        time.sleep(0.5)
        self._log(job, "[DEMO] Installer VM deployed")

    def deploy_mvms(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[DEMO] Deploying {len(config.mvms)} MVMs")
        import time

        for mvm in config.mvms:
            time.sleep(0.5)
            self._log(job, f"[DEMO] MVM {mvm.name} deployed")

    def deploy_pfmp(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[DEMO] Deploying PFMP across MVMs")
        import time

        # Simulate 1-3 hour deployment compressed
        for pct in [25, 50, 75, 100]:
            time.sleep(0.5)
            self._log(job, f"[DEMO] PFMP installation {pct}% complete")
        self._log(job, "[DEMO] PFMP deployment complete; login prompt available")

    def deploy_additional_vm(
        self, job: Job, config: DeploymentConfiguration, vm_type: AdditionalVMType
    ):
        self._log(job, f"[DEMO] Deploying additional VM {vm_type.value}")
        import time

        time.sleep(0.5)
        self._log(job, "[DEMO] Additional VM deployed")

    def cleanup(self, job: Job, config: DeploymentConfiguration, save_file_path: str):
        self._log(job, f"[DEMO] Cleaning up resources from {save_file_path}")

    def _log(self, job: Job, message: str):
        if job.log is not None:
            job.log.append(message)
