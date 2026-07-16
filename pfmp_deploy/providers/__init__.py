"""Hypervisor provider implementations."""

from .base import DemoProvider, HypervisorProvider
from .images import ImageTransfer
from .kvm import KVMProvider
from .kvm_host_setup import KVMHostSetup
from .nutanix import NutanixProvider
from .openshift import OpenShiftProvider
from .vmware import VMwareProvider

PROVIDER_REGISTRY: dict[str, type[HypervisorProvider]] = {
    "vmware": VMwareProvider,
    "kvm": KVMProvider,
    "nutanix": NutanixProvider,
    "openshift": OpenShiftProvider,
    "demo": DemoProvider,
}

__all__ = [
    "HypervisorProvider",
    "DemoProvider",
    "VMwareProvider",
    "KVMProvider",
    "NutanixProvider",
    "OpenShiftProvider",
    "PROVIDER_REGISTRY",
    "ImageTransfer",
    "KVMHostSetup",
]
