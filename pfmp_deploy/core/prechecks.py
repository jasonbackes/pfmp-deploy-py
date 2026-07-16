"""Pre-check orchestrator for deployment readiness."""

from __future__ import annotations

import ipaddress
from pathlib import Path

from .models import DeploymentConfiguration, Job
from .validation import is_valid_ip, validate_configuration


class PrecheckResult:
    """Collect pre-check outcomes."""

    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.passed: list[str] = []

    def add_error(self, msg: str):
        self.errors.append(msg)

    def add_warning(self, msg: str):
        self.warnings.append(msg)

    def add_passed(self, msg: str):
        self.passed.append(msg)

    def is_ok(self) -> bool:
        return not self.errors


def _duplicate_check(values: list[str], label: str, result: PrecheckResult):
    """Check for duplicate non-empty values."""
    seen: dict[str, int] = {}
    for v in values:
        if not v:
            continue
        seen[v] = seen.get(v, 0) + 1
    for v, count in seen.items():
        if count > 1:
            result.add_error(f"Duplicate {label} detected: {v}")


def _space_thresholds(config: DeploymentConfiguration, result: PrecheckResult):
    """Warn on available space thresholds for first PFMP and additional VMs."""
    # First PFMP requires ~4TB on KVM, additional MVMs ~2TB. For other providers this is a warning.
    if config.environment.value == "kvm":
        result.add_warning("KVM deployment requires ~4TB free on first PFMP / 2TB for additional VMs")
    else:
        result.add_passed("Space threshold check is provider-specific; verify datastore manually")


def _dns_ntp_verify(config: DeploymentConfiguration, result: PrecheckResult):
    """Check DNS and NTP connectivity if enabled."""
    if not config.global_settings.dns_ntp_verification_enabled:
        result.add_warning("DNS/NTP verification is disabled")
        return
    # No actual network checks in this skeleton; in real provider use SSH or ping.
    dns = config.global_settings.primary_dns
    ntp = config.global_settings.ntp
    if dns and not is_valid_ip(dns):
        result.add_warning(f"Primary DNS {dns!r} is not a valid IP")
    if ntp and not is_valid_ip(ntp) and not _is_valid_fqdn(ntp):
        result.add_warning(f"NTP {ntp!r} is not a valid IP or FQDN")
    result.add_passed("DNS/NTP verification configured (live check requires provider connectivity)")


def _is_valid_fqdn(value: str) -> bool:
    import re
    return bool(re.match(r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+\.?$", value))


def run_prechecks(config: DeploymentConfiguration) -> PrecheckResult:
    """Run the full pre-check suite."""
    result = PrecheckResult()

    validation = validate_configuration(config)
    for err in validation.errors:
        result.add_error(err)
    for warn in validation.warnings:
        result.add_warning(warn)

    # Duplicate IP/name checks across installer, MVMs, and additional VMs.
    # PFMP IP ranges intentionally overlap MVM management/data IPs, so they are
    # validated separately (five-contiguous-IP rule in validation.py).
    all_ips = [config.installer.management.ip_address]
    all_hostnames = [config.installer.hostname]
    for mvm in config.mvms:
        all_ips.extend([mvm.management.ip_address, mvm.data1.ip_address, mvm.data2.ip_address])
        all_hostnames.append(mvm.hostname)
    for vm in config.additional_vms:
        all_ips.append(vm.management.ip_address)
        all_hostnames.append(vm.hostname)

    _duplicate_check(all_ips, "IP address", result)
    _duplicate_check(all_hostnames, "hostname", result)

    # PFMP range internal duplicate check
    for label, ips in [
        ("Management", config.pfmp.flex_node_mgmt_ips),
        ("Data 1", config.pfmp.flex_data1_ips),
        ("Data 2", config.pfmp.flex_data2_ips),
    ]:
        seen = set()
        for ip in ips:
            if not ip:
                continue
            if ip in seen:
                result.add_error(f"Duplicate IP in PFMP {label} range: {ip}")
            seen.add(ip)

    _space_thresholds(config, result)
    _dns_ntp_verify(config, result)

    if result.is_ok() and not result.errors:
        result.add_passed("All pre-checks passed")
    return result
