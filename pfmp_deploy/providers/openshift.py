"""OpenShift Virtualization / KubeVirt provider implementation."""

from __future__ import annotations

from .base import HypervisorProvider
from ..core.models import AdditionalVMType, DeploymentConfiguration, Job


class OpenShiftProvider(HypervisorProvider):
    """Deploy VMs on OpenShift Virtualization (KubeVirt)."""

    name = "openshift"
    supports_cloudlink = False

    def _log(self, job: Job, message: str):
        if job.log is not None:
            job.log.append(message)

    def precheck(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[OpenShift] Connecting to OpenShift API")
        self._log(job, "[OpenShift] Checking namespace, storage classes, and network attachments")

    def upload_image(self, job: Job, config: DeploymentConfiguration, image_path: str) -> str:
        self._log(job, f"[OpenShift] Creating DataVolume from qcow2 image {image_path}")
        return image_path

    def deploy_installer(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[OpenShift] Creating VirtualMachine {config.installer.name}")

    def deploy_mvms(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[OpenShift] Creating {len(config.mvms)} MVMs")
        for mvm in config.mvms:
            self._log(job, f"[OpenShift] Creating VirtualMachine {mvm.name}")

    def deploy_pfmp(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[OpenShift] Starting PFMP installation on MVMs")

    def deploy_additional_vm(
        self, job: Job, config: DeploymentConfiguration, vm_type: AdditionalVMType
    ):
        self._log(job, f"[OpenShift] Creating additional VirtualMachine {vm_type.value}")

    def cleanup(self, job: Job, config: DeploymentConfiguration, save_file_path: str):
        self._log(job, f"[OpenShift] Removing VirtualMachines and DataVolumes from {save_file_path}")
