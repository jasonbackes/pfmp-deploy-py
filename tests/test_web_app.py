"""Integration tests for the Flask web application."""

import json

import pytest

from pfmp_deploy.web.app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_react_build(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"PFMP Deploy" in res.data


def test_api_state(client):
    res = client.get("/api/state")
    assert res.status_code == 200
    data = res.get_json()
    assert "config" in data
    assert "jobs" in data


def test_api_password_check(client):
    res = client.post("/api/password-check", json={"password": "Password123!", "username": "installer"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is False


def test_api_precheck(client):
    config = {
        "environment": "demo",
        "installer": {
            "name": "installer",
            "hostname": "installer.example.com",
            "management": {"ip_address": "10.0.0.100", "subnet_mask": "255.255.255.0", "gateway": "10.0.0.1"},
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
    client.post("/api/config", json=config)
    res = client.post("/api/precheck")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True


def test_api_deploy_demo_installer(client):
    config = {
        "environment": "demo",
        "installer": {
            "name": "installer",
            "hostname": "installer.example.com",
            "management": {"ip_address": "10.0.0.100", "subnet_mask": "255.255.255.0", "gateway": "10.0.0.1"},
        },
    }
    res = client.post("/api/config", json=config)
    assert res.status_code == 200
    res = client.post("/api/steps/installer/deploy")
    assert res.status_code == 200
    data = res.get_json()
    assert "job_id" in data
