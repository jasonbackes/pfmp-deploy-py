"""Tests for the pfmp-deploy CLI."""

import json

import pytest

from pfmp_deploy.cli import main


@pytest.fixture
def demo_config(tmp_path):
    config = {
        "environment": "demo",
        "global_settings": {"eps_project_id": "PR-12345678"},
        "installer": {
            "name": "installer",
            "hostname": "installer.example.com",
            "management": {"ip_address": "10.0.0.100", "subnet_mask": "255.255.255.0", "gateway": "10.0.0.1"},
            "image_path": "demo.ova",
            "root_password": "__SECRET__",
        },
        "mvms": [
            {"name": "mvm-1", "hostname": "mvm-1.example.com", "management": {"ip_address": "10.0.0.150"}, "data1": {"ip_address": "10.0.1.150"}, "data2": {"ip_address": "10.0.2.150"}},
            {"name": "mvm-2", "hostname": "mvm-2.example.com", "management": {"ip_address": "10.0.0.151"}, "data1": {"ip_address": "10.0.1.151"}, "data2": {"ip_address": "10.0.2.151"}},
            {"name": "mvm-3", "hostname": "mvm-3.example.com", "management": {"ip_address": "10.0.0.152"}, "data1": {"ip_address": "10.0.1.152"}, "data2": {"ip_address": "10.0.2.152"}},
        ],
        "pfmp": {
            "production_fqdn": "pfmp.example.com",
            "first_mgmt_ip": "10.0.0.150",
            "flex_node_mgmt_ips": ["10.0.0.150", "10.0.0.151", "10.0.0.152", "10.0.0.153", "10.0.0.154"],
            "flex_data1_ips": ["10.0.1.150", "10.0.1.151", "10.0.1.152", "10.0.1.153", "10.0.1.154"],
            "flex_data2_ips": ["10.0.2.150", "10.0.2.151", "10.0.2.152", "10.0.2.153", "10.0.2.154"],
        },
    }
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return str(path)


def test_cli_validate_ok(demo_config):
    assert main(["validate", "--config", demo_config]) == 0


def test_cli_precheck_ok(demo_config):
    assert main(["precheck", "--config", demo_config]) == 0


def test_cli_password_check_fail():
    assert main(["password-check", "--password", "password123"]) == 1


def test_cli_password_check_ok():
    assert main(["password-check", "--password", "Xy7$9zQw!2"]) == 0


def test_cli_deploy_installer_demo(demo_config):
    code = main([
        "deploy", "installer",
        "--config", demo_config,
        "--password", "installer.root_password=Xy7$9zQw!2",
    ])
    assert code == 0


def test_cli_deploy_all_demo(demo_config):
    code = main([
        "deploy", "all",
        "--config", demo_config,
        "--password", "installer.root_password=Xy7$9zQw!2",
    ])
    assert code == 0


def test_cli_password_override_applied(demo_config, capsys):
    # Deploy installer prints the VM name; override the name via --set
    code = main([
        "deploy", "installer",
        "--config", demo_config,
        "--set", "installer.name=custom-installer",
    ])
    out = capsys.readouterr().out
    assert code == 0
    assert "custom-installer" in out
