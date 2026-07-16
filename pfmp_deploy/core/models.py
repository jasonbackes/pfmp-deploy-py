"""Pydantic models for PFMP Deploy configuration and runtime state."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Environment(str, Enum):
    """Supported deployment environments."""

    VMWARE = "vmware"
    KVM = "kvm"
    NUTANIX = "nutanix"
    OPENSHIFT = "openshift"
    DEMO = "demo"


class AdditionalVMType(str, Enum):
    """Additional VM types deployable in Step 6."""

    JUMP_SERVER = "jump_server"
    CLOUDLINK = "cloudlink"
    SCG = "scg"
    POLICY_MANAGER = "policy_manager"


class NetworkInterface(BaseModel):
    """Network interface definition for a VM or host."""

    hostname: str = ""
    ip_address: str = ""
    subnet_mask: str = ""
    gateway: str = ""
    vlan_id: int | None = None
    is_oob: bool = False


class NetworkPlan(BaseModel):
    """IP/hostname planning for a single network role."""

    name: str
    vlan_id: int | None = None
    network_address: str = ""
    subnet_mask: str = ""
    gateway: str = ""
    primary_dns: str = ""
    secondary_dns: str = ""
    dns_suffix: str = ""
    ip_pool_start: str = ""
    ip_pool_end: str = ""


class Credentials(BaseModel):
    """Generic credentials block."""

    username: str = ""
    password: str = ""


class HypervisorConnection(BaseModel):
    """Connection details for a hypervisor."""

    host: str = ""
    username: str = ""
    password: str = ""
    datacenter: str = ""
    cluster: str = ""
    datastore: str = ""
    verify_ssl: bool = True


class VMConfig(BaseModel):
    """Base VM configuration."""

    name: str = ""
    hostname: str = ""
    management: NetworkInterface = Field(default_factory=NetworkInterface)
    data1: NetworkInterface = Field(default_factory=NetworkInterface)
    data2: NetworkInterface = Field(default_factory=NetworkInterface)
    data3: NetworkInterface = Field(default_factory=NetworkInterface)
    data4: NetworkInterface = Field(default_factory=NetworkInterface)
    oob: NetworkInterface | None = None
    cpu: int = 4
    memory_gb: int = 16
    image_path: str = ""
    disk_gb: int = 100
    root_password: str = ""


class InstallerVMConfig(VMConfig):
    """Installer VM configuration (Step 3)."""

    pass


class MVMConfig(VMConfig):
    """Management VM configuration (Step 4)."""

    management_cluster_host: str = ""


class PFMPConfig(BaseModel):
    """PFMP production deployment configuration (Step 5)."""

    production_fqdn: str = ""
    production_ip: str = ""
    first_mgmt_ip: str = ""
    flex_node_mgmt_ips: list[str] = Field(default_factory=list)
    flex_data1_ips: list[str] = Field(default_factory=list)
    flex_data2_ips: list[str] = Field(default_factory=list)
    flex_data3_ips: list[str] = Field(default_factory=list)
    flex_data4_ips: list[str] = Field(default_factory=list)
    flex_oob_mgmt_ips: list[str] = Field(default_factory=list)
    use_oob: bool = False


class AdditionalVMConfig(VMConfig):
    """Additional VM (Step 6)."""

    vm_type: AdditionalVMType = AdditionalVMType.JUMP_SERVER
    count: int = 1


class GlobalSettings(BaseModel):
    """Global wizard settings."""

    analytics_enabled: bool = True
    dns_ntp_verification_enabled: bool = True
    eps_project_id: str = ""
    domain: str = ""
    primary_dns: str = ""
    secondary_dns: str = ""
    ntp: str = ""
    timezone: str = ""


class DeploymentConfiguration(BaseModel):
    """Unified deployment configuration."""

    version: str = "1.0"
    environment: Environment = Environment.VMWARE
    global_settings: GlobalSettings = Field(default_factory=GlobalSettings)
    hypervisor: HypervisorConnection = Field(default_factory=HypervisorConnection)
    installer: InstallerVMConfig = Field(default_factory=InstallerVMConfig)
    mvms: list[MVMConfig] = Field(default_factory=list)
    pfmp: PFMPConfig = Field(default_factory=PFMPConfig)
    additional_vms: list[AdditionalVMConfig] = Field(default_factory=list)
    networks: list[NetworkPlan] = Field(default_factory=list)
    saved_at: str | None = None

    @model_validator(mode="after")
    def validate_mvm_count(self):
        if self.mvms and len(self.mvms) != 3:
            raise ValueError("PFMP requires exactly 3 MVMs")
        return self


class JobStatus(str, Enum):
    """Job lifecycle statuses."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DeploymentStep(str, Enum):
    """Deployment wizard steps."""

    ENVIRONMENT = "environment"
    EPS_PROJECT = "eps_project"
    INSTALLER = "installer"
    MVMS = "mvms"
    PFMP = "pfmp"
    ADDITIONAL_VMS = "additional_vms"


class Job(BaseModel):
    """Async deployment job."""

    id: str
    name: str
    step: DeploymentStep
    status: JobStatus = JobStatus.QUEUED
    message: str = ""
    log: list[str] = Field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    result: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="allow")


class WizardState(BaseModel):
    """Current wizard state."""

    config: DeploymentConfiguration = Field(default_factory=DeploymentConfiguration)
    step_status: dict[str, str] = Field(default_factory=dict)
    unlocked_steps: list[str] = Field(default_factory=list)
    jobs: list[Job] = Field(default_factory=list)
    current_job_id: str | None = None
