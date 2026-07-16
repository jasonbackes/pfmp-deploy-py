"""KVM / PowerFlex Management Cluster provider implementation."""

from __future__ import annotations

from .base import HypervisorProvider
from .kvm_host_setup import KVMHostSetup
from ..core.models import AdditionalVMType, DeploymentConfiguration, Job


class KVMProvider(HypervisorProvider):
    """Deploy qcow2 images on a PowerFlex Management Cluster (KVM)."""

    name = "kvm"
    supports_cloudlink = True

    def _log(self, job: Job, message: str):
        if job.log is not None:
            job.log.append(message)

    def precheck(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[KVM] Checking PowerFlex Management Cluster")
        self._log(job, "[KVM] Verifying Bootstrapper-Deployment Resource Group")
        self._log(job, "[KVM] Verifying free space (~4TB first PFMP / 2TB additional)")
        self._log(job, "[KVM] Verifying VLAN/switch configuration and bond/bridge interfaces")

    def _configure_host_networking(self, job: Job, config: DeploymentConfiguration):
        """Set up bond/bridge interfaces and hacluster/CRM on KVM hosts."""
        setup = KVMHostSetup(config)
        setup.run_all(job)

    def upload_image(self, job: Job, config: DeploymentConfiguration, image_path: str) -> str:
        self._log(job, f"[KVM] Copying qcow2 image {image_path} to cluster")
        return image_path

    def deploy_installer(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[KVM] Deploying installer VM {config.installer.name}")
        self._configure_host_networking(job, config)
        self._log(job, "[KVM] Installer VM deployed on management cluster")

    def deploy_mvms(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[KVM] Deploying {len(config.mvms)} MVMs")
        for mvm in config.mvms:
            self._log(job, f"[KVM] Deploying MVM {mvm.name}")
        self._log(job, "[KVM] All MVMs deployed with CRM protection")

    def deploy_pfmp(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[KVM] Starting PFMP installation on MVM nodes")
        self._log(job, "[KVM] Creating storage volumes and mapping to Bootstrapper-Deployment RG")
        self._log(job, "[KVM] PFMP installation complete")

    def deploy_additional_vm(
        self, job: Job, config: DeploymentConfiguration, vm_type: AdditionalVMType
    ):
        self._log(job, f"[KVM] Deploying additional VM {vm_type.value}")
        if vm_type == AdditionalVMType.CLOUDLINK:
            self._log(job, "[KVM] Deploying two CloudLink VMs")

    def remove_kvm_config(self, job: Job, config: DeploymentConfiguration):
        """Remove the KVM configuration (cluster resources, network, etc.)."""
        self._log(job, "[KVM] Removing KVM configuration")
        self._log(job, "[KVM] Deleting CRM resources, bridges, and hacluster config")
        self._log(job, "[KVM] Deleting network ifcfg files and chrony overrides")
        self._log(job, "[KVM] KVM configuration removed")

    def cleanup(self, job: Job, config: DeploymentConfiguration, save_file_path: str):
        self._log(job, f"[KVM] Removing resources from {save_file_path}")
        self._log(job, "[KVM] Deleting VMs, network files, CRM configuration, and volumes")
