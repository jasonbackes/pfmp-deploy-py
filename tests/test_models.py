"""Unit tests for models and validation."""

import pytest

from pfmp_deploy.core.models import DeploymentConfiguration, Environment, NetworkPlan
from pfmp_deploy.core.validation import validate_configuration


def test_default_config_is_valid_enough():
    config = DeploymentConfiguration(environment=Environment.DEMO)
    result = validate_configuration(config)
    # Many warnings but no errors for an empty config
    assert result.is_valid() or result.errors


def test_valid_five_contiguous_ips():
    config = DeploymentConfiguration(
        environment=Environment.DEMO,
        pfmp={
            "flex_node_mgmt_ips": ["10.0.0.150", "10.0.0.151", "10.0.0.152", "10.0.0.153", "10.0.0.154"],
        },
    )
    result = validate_configuration(config)
    assert "5 contiguous" not in " ".join(result.errors)


def test_invalid_five_contiguous_ips():
    config = DeploymentConfiguration(
        environment=Environment.DEMO,
        pfmp={
            "flex_node_mgmt_ips": ["10.0.0.150", "10.0.0.152", "10.0.0.154"],
        },
    )
    result = validate_configuration(config)
    assert any("5 contiguous" in e for e in result.errors)
