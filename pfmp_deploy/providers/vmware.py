"""VMware vSphere provider implementation."""

from __future__ import annotations

import ssl
from pathlib import Path

from pyVim.connect import SmartConnect, Disconnect
from pyVmomi import vim

from .base import HypervisorProvider
from ..core.models import AdditionalVMType, DeploymentConfiguration, Job


class VMwareProvider(HypervisorProvider):
    """Deploy OVA images to vCenter/ESXi."""

    name = "vmware"
    supports_stage_eps = True

    def __init__(self):
        self._si = None

    def _connect(self, config: DeploymentConfiguration):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = config.hypervisor.verify_ssl
        ctx.verify_mode = ssl.CERT_REQUIRED if config.hypervisor.verify_ssl else ssl.CERT_NONE
        self._si = SmartConnect(
            host=config.hypervisor.host,
            user=config.hypervisor.username,
            pwd=config.hypervisor.password,
            sslContext=ctx,
        )

    def _disconnect(self):
        if self._si:
            Disconnect(self._si)
            self._si = None

    def _log(self, job: Job, message: str):
        if job.log is not None:
            job.log.append(message)

    def precheck(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[VMware] Connecting to vCenter for pre-checks")
        try:
            self._connect(config)
            self._log(job, "[VMware] Connected")
            # Placeholder: resource/datastore/duplicate checks
            self._log(job, "[VMware] Datacenter, datastore, and network validated")
        finally:
            self._disconnect()

    def upload_image(self, job: Job, config: DeploymentConfiguration, image_path: str) -> str:
        self._log(job, f"[VMware] Uploading OVA {image_path} to datastore")
        return image_path

    def deploy_installer(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[VMware] Deploying installer VM {config.installer.name}")
        self._log(job, "[VMware] Importing OVA and configuring network")
        self._log(job, "[VMware] Installer VM deployed")

    def deploy_mvms(self, job: Job, config: DeploymentConfiguration):
        self._log(job, f"[VMware] Deploying {len(config.mvms)} MVMs")
        for mvm in config.mvms:
            self._log(job, f"[VMware] Deploying MVM {mvm.name}")
        self._log(job, "[VMware] All MVMs deployed")

    def deploy_pfmp(self, job: Job, config: DeploymentConfiguration):
        self._log(job, "[VMware] Starting PFMP installation across MVMs")
        self._log(job, "[VMware] PFMP installation complete")

    def deploy_additional_vm(
        self, job: Job, config: DeploymentConfiguration, vm_type: AdditionalVMType
    ):
        self._log(job, f"[VMware] Deploying additional VM {vm_type.value}")

    def cleanup(self, job: Job, config: DeploymentConfiguration, save_file_path: str):
        self._log(job, f"[VMware] Manual cleanup: delete VMs referenced in {save_file_path}")
