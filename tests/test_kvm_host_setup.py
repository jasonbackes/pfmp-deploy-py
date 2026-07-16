"""Tests for KVM host setup helpers."""

from pfmp_deploy.core.models import DeploymentConfiguration, Environment
from pfmp_deploy.providers.kvm_host_setup import KVMHostSetup


def test_kvm_host_setup_logs_all_steps():
    config = DeploymentConfiguration(environment=Environment.KVM)
    setup = KVMHostSetup(config)
    job = type("Job", (), {"log": []})()
    setup.run_all(job)
    assert any("bond" in m for m in job.log)
    assert any("hacluster" in m for m in job.log)
    assert any("CRM" in m for m in job.log)
    assert any("chrony" in m for m in job.log)
    assert any("OOB" in m for m in job.log)
