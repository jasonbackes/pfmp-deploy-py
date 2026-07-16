"""Nutanix AHV provider implementation."""

from __future__ import annotations

from .base import HypervisorProvider
from ..core.models import AdditionalVMType, DeploymentConfiguration, Job


class NutanixProvider(HypervisorProvider):
    """Deploy qcow2 images to Nutanix AHV via Prism Central."""

    name = "nutanix"
    supports_cloudlink = False
    supports_stage_eps = True

    def _log(self, job: Job, message: str):
        if job.log is not None:
            job.log.append(message)

    def precheck(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[Nutanix] Connecting to Prism Central")
        self._log(job, "[Nutanix] Checking cluster resources, storage container, and networks")

    def upload_image(self, job: Job, config: DeploymentConfiguration, image_path: str) -> str:
        self._log(job, f"[Nutanix] Uploading qcow2 image {image_path} to Image Service")
        return image_path

    def deploy_installer(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[Nutanix] Creating VM from image for installer {config.installer.name}")

    def deploy_mvms(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[Nutanix] Creating {len(config.mvms)} MVMs on AHV")
        for mvm in config.mvms:
            self._log(job, f"[Nutanix] Creating MVM {mvm.name}")

    def deploy_pfmp(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[Nutanix] Starting PFMP installation on MVMs")

    def deploy_additional_vm(
        self, job: Job, config: DeploymentConfiguration, vm_type: AdditionalVMType
    ):
        self._log(job, f"[Nutanix] Creating additional VM {vm_type.value}")

    def cleanup(self, job: Job, config: DeploymentConfiguration, save_file_path: str):
        self._log(job, f"[Nutanix] Removing VMs and images from {save_file_path}")
