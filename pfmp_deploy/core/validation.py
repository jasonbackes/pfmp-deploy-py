"""Validation utilities for PFMP Deploy."""

from __future__ import annotations

import ipaddress
import re
from pathlib import Path

from .models import (
    DeploymentConfiguration,
    Environment,
    NetworkPlan,
    VMConfig,
)


class ValidationError(Exception):
    """Raised when a configuration validation fails."""

    pass


class ValidationResult:
    """Collect validation errors."""

    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def add_error(self, msg: str):
        self.errors.append(msg)

    def add_warning(self, msg: str):
        self.warnings.append(msg)

    def is_valid(self) -> bool:
        return not self.errors

    def raise_if_errors(self):
        if self.errors:
            raise ValidationError("; ".join(self.errors))


def is_valid_ip(value: str) -> bool:
    """Return True if *value* is a valid IPv4/IPv6 address."""
    if not value:
        return False
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def is_valid_fqdn(value: str) -> bool:
    """Return True if *value* looks like a fully-qualified domain name."""
    if not value:
        return False
    return bool(re.match(r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+\.?$", value))


def _parse_ip(ip: str) -> int:
    """Return integer representation of an IPv4 address."""
    return int(ipaddress.IPv4Address(ip))


def _are_contiguous(ips: list[str], count: int = 5) -> bool:
    """Check if *ips* contains at least *count* contiguous addresses."""
    if len(ips) < count:
        return False
    sorted_ints = sorted(int(ipaddress.IPv4Address(ip)) for ip in ips if is_valid_ip(ip))
    if len(sorted_ints) < count:
        return False
    # Check any window of size count
    for i in range(len(sorted_ints) - count + 1):
        window = sorted_ints[i : i + count]
        if all(window[j] + 1 == window[j + 1] for j in range(count - 1)):
            return True
    return False


def validate_global_settings(config: DeploymentConfiguration, result: ValidationResult):
    """Validate global settings."""
    gs = config.global_settings
    if not gs.eps_project_id:
        result.add_warning("EPS Project ID is empty; PFMP wizard allows PR-12345678 placeholder")
    if gs.primary_dns and not is_valid_ip(gs.primary_dns):
        result.add_error(f"Invalid primary DNS IP: {gs.primary_dns}")
    if gs.secondary_dns and not is_valid_ip(gs.secondary_dns):
        result.add_error(f"Invalid secondary DNS IP: {gs.secondary_dns}")
    if gs.ntp and not is_valid_ip(gs.ntp):
        # NTP can be a hostname or IP
        if not is_valid_fqdn(gs.ntp):
            result.add_warning(f"NTP value {gs.ntp!r} is not a valid IP or FQDN")


def validate_hypervisor(config: DeploymentConfiguration, result: ValidationResult):
    """Validate hypervisor connection block."""
    if config.environment == Environment.DEMO:
        return
    h = config.hypervisor
    if not h.host:
        result.add_error("Hypervisor host is required")
    if not h.username:
        result.add_error("Hypervisor username is required")
    if config.environment == Environment.VMWARE:
        if not h.datacenter:
            result.add_warning("vCenter datacenter not specified")
        if not h.datastore:
            result.add_warning("vCenter datastore not specified")


def validate_network_plan(plan: NetworkPlan, result: ValidationResult):
    """Validate a network plan."""
    if plan.gateway and not is_valid_ip(plan.gateway):
        result.add_error(f"[{plan.name}] Invalid gateway: {plan.gateway}")
    if plan.subnet_mask and not is_valid_ip(plan.subnet_mask):
        result.add_error(f"[{plan.name}] Invalid subnet mask: {plan.subnet_mask}")
    if plan.ip_pool_start and not is_valid_ip(plan.ip_pool_start):
        result.add_error(f"[{plan.name}] Invalid pool start: {plan.ip_pool_start}")
    if plan.ip_pool_end and not is_valid_ip(plan.ip_pool_end):
        result.add_error(f"[{plan.name}] Invalid pool end: {plan.ip_pool_end}")


def validate_five_contiguous_ips(config: DeploymentConfiguration, result: ValidationResult):
    """Enforce the five-contiguous-IP rule per network range."""
    by_name = {n.name: n for n in config.networks}
    ranges = [
        ("Management", config.pfmp.flex_node_mgmt_ips),
        ("Data 1", config.pfmp.flex_data1_ips),
        ("Data 2", config.pfmp.flex_data2_ips),
        ("Data 3", config.pfmp.flex_data3_ips),
        ("Data 4", config.pfmp.flex_data4_ips),
        ("OOB", config.pfmp.flex_oob_mgmt_ips),
    ]
    for label, ips in ranges:
        if not ips:
            continue
        if not _are_contiguous(ips, 5):
            result.add_error(f"{label} PFMP range must contain at least 5 contiguous IPs")


def validate_vm_config(vm: VMConfig, result: ValidationResult, label: str = "VM"):
    """Validate a generic VM config."""
    if not vm.name:
        result.add_error(f"{label} name is required")
    if not vm.hostname:
        result.add_warning(f"{label} hostname is empty")
    if not is_valid_ip(vm.management.ip_address):
        result.add_error(f"{label} management IP is invalid: {vm.management.ip_address}")
    if not Path(vm.image_path).exists() and vm.image_path:
        result.add_warning(f"{label} image not found: {vm.image_path}")


def validate_configuration(config: DeploymentConfiguration) -> ValidationResult:
    """Validate a complete deployment configuration."""
    result = ValidationResult()
    validate_global_settings(config, result)
    validate_hypervisor(config, result)
    for plan in config.networks:
        validate_network_plan(plan, result)
    validate_five_contiguous_ips(config, result)
    validate_vm_config(config.installer, result, "Installer VM")
    for idx, mvm in enumerate(config.mvms):
        validate_vm_config(mvm, result, f"MVM {idx + 1}")
    if config.pfmp.production_fqdn and not is_valid_fqdn(config.pfmp.production_fqdn):
        result.add_error(f"Invalid PFMP production FQDN: {config.pfmp.production_fqdn}")
    return result
