"""Tests for pre-check and password policy modules."""

import pytest

from pfmp_deploy.core.models import DeploymentConfiguration, Environment
from pfmp_deploy.core.password_policy import check_password
from pfmp_deploy.core.prechecks import run_prechecks


def test_password_policy_valid():
    violations = check_password("Xy7$9zQw!2", username="installer", host="host.example.com")
    assert violations == []


def test_password_policy_invalid():
    violations = check_password("password123", username="installer", host="host.example.com")
    assert any("dictionary" in v for v in violations)


def test_prechecks_pass_for_valid_demo_config():
    config = DeploymentConfiguration(
        environment=Environment.DEMO,
        installer={
            "name": "installer",
            "hostname": "installer.example.com",
            "management": {"ip_address": "10.0.0.100", "subnet_mask": "255.255.255.0", "gateway": "10.0.0.1"},
        },
        mvms=[
            {"name": "mvm-1", "hostname": "mvm-1.example.com", "management": {"ip_address": "10.0.0.150"}, "data1": {"ip_address": "10.0.1.150"}, "data2": {"ip_address": "10.0.2.150"}},
            {"name": "mvm-2", "hostname": "mvm-2.example.com", "management": {"ip_address": "10.0.0.151"}, "data1": {"ip_address": "10.0.1.151"}, "data2": {"ip_address": "10.0.2.151"}},
            {"name": "mvm-3", "hostname": "mvm-3.example.com", "management": {"ip_address": "10.0.0.152"}, "data1": {"ip_address": "10.0.1.152"}, "data2": {"ip_address": "10.0.2.152"}},
        ],
        pfmp={
            "production_fqdn": "pfmp.example.com",
            "first_mgmt_ip": "10.0.0.150",
            "flex_node_mgmt_ips": ["10.0.0.150", "10.0.0.151", "10.0.0.152", "10.0.0.153", "10.0.0.154"],
            "flex_data1_ips": ["10.0.1.150", "10.0.1.151", "10.0.1.152", "10.0.1.153", "10.0.1.154"],
            "flex_data2_ips": ["10.0.2.150", "10.0.2.151", "10.0.2.152", "10.0.2.153", "10.0.2.154"],
        },
    )
    result = run_prechecks(config)
    assert result.is_ok()


def test_prechecks_detects_duplicate_mvm_ip():
    config = DeploymentConfiguration(
        environment=Environment.DEMO,
        installer={"name": "installer", "management": {"ip_address": "10.0.0.100"}},
        mvms=[
            {"name": "mvm-1", "management": {"ip_address": "10.0.0.150"}, "data1": {"ip_address": ""}, "data2": {"ip_address": ""}},
            {"name": "mvm-2", "management": {"ip_address": "10.0.0.150"}, "data1": {"ip_address": ""}, "data2": {"ip_address": ""}},
            {"name": "mvm-3", "management": {"ip_address": "10.0.0.152"}, "data1": {"ip_address": ""}, "data2": {"ip_address": ""}},
        ],
    )
    result = run_prechecks(config)
    assert any("Duplicate IP" in e for e in result.errors)
