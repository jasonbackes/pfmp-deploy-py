"""Flask + SocketIO web application entry point."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO, emit

from ..core.jobs import JobManager
from ..core.log_config import configure_logging
from ..core.models import (
    AdditionalVMType,
    DeploymentConfiguration,
    DeploymentStep,
    Environment,
    WizardState,
)
from ..core.orchestrator import Orchestrator
from ..core.password_policy import check_password
from ..core.prechecks import run_prechecks
from ..core.eps_stage import stage_eps
from ..core.saveload import load_config, save_quickdeploy_bundle, merge_quickdeploy_passwords
from ..core.validation import ValidationResult
from ..providers import PROVIDER_REGISTRY


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "web" / "dist"),
        static_folder=str(PROJECT_ROOT / "web" / "dist" / "assets"),
        static_url_path="/assets",
    )
    app.config["SECRET_KEY"] = "dev-secret-key"
    app.json.sort_keys = False
    return app


app = create_app()
socketio = SocketIO(app, cors_allowed_origins="*")


def broadcast_state():
    socketio.emit("state", orchestrator.state.model_dump())


# Shared state
orchestrator = Orchestrator(
    state=WizardState(),
    save_dir=PROJECT_ROOT / "save_files",
    job_manager=JobManager(on_status=lambda _job_id, _status: broadcast_state()),
)

# Register providers
for env, provider_cls in PROVIDER_REGISTRY.items():
    orchestrator.register_provider(env, provider_cls())

# Configure logging once
configure_logging(PROJECT_ROOT / "logs")
logger = logging.getLogger("pfmp_deploy")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state", methods=["GET"])
def get_state():
    return jsonify(orchestrator.state.model_dump())


@app.route("/api/config", methods=["POST"])
def set_config():
    try:
        data = request.get_json(force=True)
        orchestrator.state.config = DeploymentConfiguration(**data)
        return jsonify({"ok": True, "config": orchestrator.state.config.model_dump()})
    except Exception as exc:  # noqa: BLE001
        logger.exception("set_config failed")
        return jsonify({"error": str(exc)}), 400


@app.route("/api/validate", methods=["POST"])
def validate():
    result = orchestrator.validate_current_config()
    return jsonify({
        "valid": result.is_valid(),
        "errors": result.errors,
        "warnings": result.warnings,
    })


@app.route("/api/jobs", methods=["GET"])
def list_jobs():
    jobs = orchestrator.job_manager.list_jobs()
    return jsonify([job.model_dump() for job in jobs])


@app.route("/api/jobs/<job_id>/logs", methods=["GET"])
def get_job_logs(job_id: str):
    job = orchestrator.job_manager.get_job(job_id)
    if job is None:
        return jsonify({"error": "Job not found"}), 404
    return jsonify({"log": job.log, "status": job.status.value, "message": job.message})


@app.route("/api/jobs/clear", methods=["POST"])
def clear_jobs():
    orchestrator.clear_all_jobs()
    return jsonify({"ok": True})


@app.route("/api/steps/<step>/deploy", methods=["POST"])
def deploy_step(step: str):
    extra = request.get_json(silent=True) or {}
    try:
        deployment_step = DeploymentStep(step)
    except ValueError:
        return jsonify({"error": f"Unknown step: {step}"}), 400
    try:
        job = orchestrator.start_deploy_job(deployment_step, extra)
        return jsonify({"ok": True, "job_id": job.id})
    except Exception as exc:  # noqa: BLE001
        logger.exception("deploy_step failed")
        return jsonify({"error": str(exc)}), 400


@app.route("/api/save", methods=["POST"])
def save_config():
    try:
        path = orchestrator.save_full_config()
        return jsonify({"ok": True, "path": str(path.name)})
    except Exception as exc:  # noqa: BLE001
        logger.exception("save_config failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/load", methods=["POST"])
def load_config_route():
    filename = request.get_json(force=True).get("filename", "")
    path = orchestrator.save_dir / filename
    try:
        config = load_config(path)
        orchestrator.state.config = config
        return jsonify({"ok": True})
    except Exception as exc:  # noqa: BLE001
        logger.exception("load_config failed")
        return jsonify({"error": str(exc)}), 400


@app.route("/api/quickdeploy", methods=["POST"])
def quickdeploy():
    data = request.get_json(force=True) or {}
    try:
        if "filename" in data:
            config = load_config(orchestrator.save_dir / data["filename"])
            config = merge_quickdeploy_passwords(config, data.get("passwords", {}))
            orchestrator.state.config = config
        # Save a bundle with password placeholders
        password_keys = data.get("password_keys", [])
        path = save_quickdeploy_bundle(
            orchestrator.state.config,
            {k: "" for k in password_keys},
            orchestrator.save_dir,
        )
        return jsonify({"ok": True, "path": str(path.name)})
    except Exception as exc:  # noqa: BLE001
        logger.exception("quickdeploy failed")
        return jsonify({"error": str(exc)}), 400


@app.route("/api/unlock", methods=["POST"])
def unlock_all():
    orchestrator.unlock_all_steps()
    return jsonify({"ok": True})


@app.route("/api/cleanup", methods=["POST"])
def cleanup():
    data = request.get_json(silent=True) or {}
    filename = data.get("filename", "")
    provider = orchestrator.get_provider()
    if provider is None:
        return jsonify({"error": "No provider registered for environment"}), 400
    # Start a cleanup job
    job = orchestrator.job_manager.create_job("Cleanup", DeploymentStep.ADDITIONAL_VMS)
    save_path = orchestrator.save_dir / filename

    def _cleanup(j):
        provider.cleanup(j, orchestrator.state.config, str(save_path))

    orchestrator.job_manager.run_job(job.id, _cleanup)
    return jsonify({"ok": True, "job_id": job.id})


@app.route("/api/precheck", methods=["POST"])
def precheck():
    """Run full pre-check suite on current config."""
    try:
        result = run_prechecks(orchestrator.state.config)
        return jsonify({
            "ok": result.is_ok(),
            "errors": result.errors,
            "warnings": result.warnings,
            "passed": result.passed,
        })
    except Exception as exc:  # noqa: BLE001
        logger.exception("precheck failed")
        return jsonify({"error": str(exc)}), 400


@app.route("/api/password-check", methods=["POST"])
def password_check():
    """Check a password against SLES policy."""
    data = request.get_json(force=True) or {}
    password = data.get("password", "")
    username = data.get("username", "")
    host = data.get("host", "")
    violations = check_password(password, username, host)
    return jsonify({"ok": not violations, "violations": violations})


@app.route("/api/logs", methods=["GET"])
def get_logs():
    """Stream the application log file."""
    log_path = PROJECT_ROOT / "logs" / "pfmp_deploy.log"
    if not log_path.exists():
        return jsonify({"log": ""})
    text = log_path.read_text(encoding="utf-8")
    return jsonify({"log": text})


@app.route("/api/eps-stage", methods=["POST"])
def eps_stage_route():
    """Stage EPS file on installer VM (VMware)."""
    data = request.get_json(force=True) or {}
    eps_path = data.get("eps_path", "")
    job = orchestrator.job_manager.create_job("Stage EPS", DeploymentStep.INSTALLER)

    def _stage(j):
        stage_eps(j, orchestrator.state.config, eps_path)

    orchestrator.job_manager.run_job(job.id, _stage)
    return jsonify({"ok": True, "job_id": job.id})


@app.route("/api/remove-kvm-config", methods=["POST"])
def remove_kvm_config():
    """Remove the KVM configuration (cluster resources, network, etc.)."""
    job = orchestrator.job_manager.create_job("Remove KVM Configuration", DeploymentStep.ADDITIONAL_VMS)
    orchestrator.job_manager.run_job(job.id, orchestrator.remove_kvm_config)
    return jsonify({"ok": True, "job_id": job.id})


@app.route("/api/transfer-installer-image", methods=["POST"])
def transfer_installer_image():
    """Validate and copy the installer image to the target path."""
    job = orchestrator.job_manager.create_job("Transfer Installer Image", DeploymentStep.INSTALLER)
    orchestrator.job_manager.run_job(job.id, orchestrator.transfer_installer_image)
    return jsonify({"ok": True, "job_id": job.id})


@app.route("/api/run-installer", methods=["POST"])
def run_installer():
    """Run the PFMP installer on the installer VM via SSH."""
    job = orchestrator.job_manager.create_job("Run PFMP Installer", DeploymentStep.PFMP)
    orchestrator.job_manager.run_job(job.id, orchestrator.run_pfmp_installer)
    return jsonify({"ok": True, "job_id": job.id})


@socketio.on("connect")
def on_connect():
    emit("state", orchestrator.state.model_dump())


@socketio.on("request_state")
def on_request_state():
    emit("state", orchestrator.state.model_dump())


def broadcast_state():
    socketio.emit("state", orchestrator.state.model_dump())


if __name__ == "__main__":
    socketio.run(app, host="127.0.0.1", port=5000, debug=True, allow_unsafe_werkzeug=True)
