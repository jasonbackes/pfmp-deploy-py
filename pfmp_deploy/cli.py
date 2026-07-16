"""Command-line interface for PFMP Deploy.

Every major automation is exposed as a single-command subcommand so it can be
scripted or run in CI without the web UI, e.g.:

    pfmp-deploy validate   --config save_files/deployConfiguration.json
    pfmp-deploy precheck   --config save_files/deployConfiguration.json
    pfmp-deploy deploy installer --config cfg.json --password installer.root_password=Secret1!
    pfmp-deploy deploy all       --config cfg.json --password installer.root_password=Secret1!
    pfmp-deploy transfer-image   --config cfg.json
    pfmp-deploy stage-eps        --config cfg.json --eps-path eps.json
    pfmp-deploy run-installer    --config cfg.json --password installer.root_password=Secret1!
    pfmp-deploy remove-kvm-config --config cfg.json
    pfmp-deploy save             --config cfg.json
    pfmp-deploy password-check   --password 'MyPassw0rd!'
    pfmp-deploy serve            --host 0.0.0.0 --port 5000
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core.jobs import JobManager
from .core.log_config import configure_logging
from .core.models import (
    AdditionalVMType,
    DeploymentConfiguration,
    DeploymentStep,
    Environment,
    WizardState,
)
from .core.orchestrator import Orchestrator
from .core.password_policy import check_password
from .core.prechecks import run_prechecks
from .core.saveload import load_config
from .core.validation import validate_configuration
from .providers import PROVIDER_REGISTRY


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SAVE_DIR = PROJECT_ROOT / "save_files"
DEFAULT_LOG_DIR = PROJECT_ROOT / "logs"


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _set_by_path(data: dict, dotted_key: str, value: str) -> None:
    """Set a nested value using a dotted path, e.g. ``installer.root_password``.

    List indices are supported numerically, e.g. ``mvms.0.root_password``.
    """
    parts = dotted_key.split(".")
    target = data
    for part in parts[:-1]:
        key: object = int(part) if part.isdigit() else part
        target = target[key]
    last = parts[-1]
    target[int(last) if last.isdigit() else last] = value


def _apply_overrides(
    config: DeploymentConfiguration,
    passwords: list[str] | None,
    sets: list[str] | None,
) -> DeploymentConfiguration:
    """Apply ``--password`` and ``--set`` key=value overrides to a config."""
    data = json.loads(config.model_dump_json())
    for pair in (passwords or []) + (sets or []):
        if "=" not in pair:
            raise SystemExit(f"Invalid override (expected key=value): {pair!r}")
        key, value = pair.split("=", 1)
        _set_by_path(data, key.strip(), value)
    return DeploymentConfiguration(**data)


def _load(args) -> DeploymentConfiguration:
    """Load a configuration file (or an empty demo config) with overrides applied."""
    if getattr(args, "config", None):
        config = load_config(Path(args.config))
    else:
        config = DeploymentConfiguration(environment=Environment.DEMO)
    if getattr(args, "env", None):
        config.environment = Environment(args.env)
    return _apply_overrides(config, getattr(args, "password", None), getattr(args, "set", None))


def _build_orchestrator(config: DeploymentConfiguration) -> Orchestrator:
    orch = Orchestrator(
        state=WizardState(config=config),
        save_dir=DEFAULT_SAVE_DIR,
        job_manager=JobManager(),
    )
    for env, provider_cls in PROVIDER_REGISTRY.items():
        orch.register_provider(env, provider_cls())
    return orch


def _print(line: str) -> None:
    print(line, flush=True)


def _run_step(orch: Orchestrator, step: DeploymentStep, extra: dict | None = None) -> int:
    """Run a deploy step synchronously, streaming logs; return an exit code."""
    job = orch.run_deploy_sync(step, extra=extra, on_log=_print)
    return 0 if job and job.status.value == "succeeded" else 1


# --------------------------------------------------------------------------- #
# Command handlers
# --------------------------------------------------------------------------- #
def cmd_validate(args) -> int:
    config = _load(args)
    result = validate_configuration(config)
    for warn in result.warnings:
        _print(f"WARNING: {warn}")
    for err in result.errors:
        _print(f"ERROR: {err}")
    if result.is_valid():
        _print("Configuration is valid.")
        return 0
    return 1


def cmd_precheck(args) -> int:
    config = _load(args)
    result = run_prechecks(config)
    for warn in result.warnings:
        _print(f"WARNING: {warn}")
    for ok in result.passed:
        _print(f"PASS: {ok}")
    for err in result.errors:
        _print(f"ERROR: {err}")
    if result.is_ok():
        _print("Pre-checks passed.")
        return 0
    return 1


def cmd_deploy(args) -> int:
    config = _load(args)
    orch = _build_orchestrator(config)

    target = args.target
    if target == "all":
        steps = [
            (DeploymentStep.INSTALLER, None),
            (DeploymentStep.MVMS, None),
            (DeploymentStep.PFMP, None),
        ]
        if args.vm_type:
            steps.append((DeploymentStep.ADDITIONAL_VMS, {"vm_type": args.vm_type}))
        for step, extra in steps:
            _print(f"=== {step.value} ===")
            code = _run_step(orch, step, extra)
            if code != 0:
                _print(f"Deployment aborted at step: {step.value}")
                return code
        _print("Full deployment completed.")
        return 0

    step_map = {
        "installer": DeploymentStep.INSTALLER,
        "mvms": DeploymentStep.MVMS,
        "pfmp": DeploymentStep.PFMP,
        "additional": DeploymentStep.ADDITIONAL_VMS,
    }
    step = step_map[target]
    extra = {"vm_type": args.vm_type} if target == "additional" else None
    return _run_step(orch, step, extra)


def cmd_transfer_image(args) -> int:
    config = _load(args)
    orch = _build_orchestrator(config)
    job = orch.job_manager.create_job("Transfer Installer Image", DeploymentStep.INSTALLER)
    finished = orch.job_manager.run_job_sync(
        job.id, orch.transfer_installer_image, on_log=_print
    )
    return 0 if finished and finished.status.value == "succeeded" else 1


def cmd_stage_eps(args) -> int:
    from .core.eps_stage import stage_eps

    config = _load(args)
    orch = _build_orchestrator(config)
    job = orch.job_manager.create_job("Stage EPS", DeploymentStep.INSTALLER)
    finished = orch.job_manager.run_job_sync(
        job.id, lambda j: stage_eps(j, config, args.eps_path), on_log=_print
    )
    return 0 if finished and finished.status.value == "succeeded" else 1


def cmd_run_installer(args) -> int:
    config = _load(args)
    orch = _build_orchestrator(config)
    job = orch.job_manager.create_job("Run PFMP Installer", DeploymentStep.PFMP)
    finished = orch.job_manager.run_job_sync(job.id, orch.run_pfmp_installer, on_log=_print)
    return 0 if finished and finished.status.value == "succeeded" else 1


def cmd_remove_kvm_config(args) -> int:
    config = _load(args)
    orch = _build_orchestrator(config)
    job = orch.job_manager.create_job("Remove KVM Configuration", DeploymentStep.ADDITIONAL_VMS)
    finished = orch.job_manager.run_job_sync(job.id, orch.remove_kvm_config, on_log=_print)
    return 0 if finished and finished.status.value == "succeeded" else 1


def cmd_save(args) -> int:
    config = _load(args)
    orch = _build_orchestrator(config)
    path = orch.save_full_config()
    _print(f"Saved configuration to {path}")
    return 0


def cmd_password_check(args) -> int:
    violations = check_password(args.password, username=args.username, host=args.host)
    if not violations:
        _print("Password meets SLES policy.")
        return 0
    for v in violations:
        _print(f"VIOLATION: {v}")
    return 1


def cmd_serve(args) -> int:
    from .web.app import app, socketio

    _print(f"Serving PFMP Deploy on http://{args.host}:{args.port}")
    socketio.run(app, host=args.host, port=args.port, allow_unsafe_werkzeug=True)
    return 0


# --------------------------------------------------------------------------- #
# Parser
# --------------------------------------------------------------------------- #
def _add_config_args(p: argparse.ArgumentParser, require_config: bool = True) -> None:
    p.add_argument("--config", "-c", required=require_config, help="Path to a deployment configuration JSON")
    p.add_argument("--env", choices=[e.value for e in Environment], help="Override the environment")
    p.add_argument(
        "--password",
        action="append",
        metavar="KEY=VALUE",
        help="Inject a secret by dotted path, e.g. installer.root_password=Secret1! (repeatable)",
    )
    p.add_argument(
        "--set",
        action="append",
        metavar="KEY=VALUE",
        help="Override any field by dotted path, e.g. hypervisor.host=vc.example.com (repeatable)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pfmp-deploy", description="PFMP Deployment Wizard CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="Validate a configuration")
    _add_config_args(p)
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("precheck", help="Run the full pre-check suite")
    _add_config_args(p)
    p.set_defaults(func=cmd_precheck)

    p = sub.add_parser("deploy", help="Deploy one step or the full stack")
    p.add_argument(
        "target",
        choices=["installer", "mvms", "pfmp", "additional", "all"],
        help="Which automation to run",
    )
    p.add_argument(
        "--vm-type",
        choices=[t.value for t in AdditionalVMType],
        help="VM type for 'additional' (or to append after 'all')",
    )
    _add_config_args(p)
    p.set_defaults(func=cmd_deploy)

    p = sub.add_parser("transfer-image", help="Validate/copy the installer image")
    _add_config_args(p)
    p.set_defaults(func=cmd_transfer_image)

    p = sub.add_parser("stage-eps", help="Stage an EPS file on the installer VM (VMware)")
    p.add_argument("--eps-path", required=True, help="Path to the EPS JSON export")
    _add_config_args(p)
    p.set_defaults(func=cmd_stage_eps)

    p = sub.add_parser("run-installer", help="Run the PFMP installer on the installer VM via SSH")
    _add_config_args(p)
    p.set_defaults(func=cmd_run_installer)

    p = sub.add_parser("remove-kvm-config", help="Remove the KVM configuration (destructive)")
    _add_config_args(p)
    p.set_defaults(func=cmd_remove_kvm_config)

    p = sub.add_parser("save", help="Save a unified configuration to save_files/")
    _add_config_args(p)
    p.set_defaults(func=cmd_save)

    p = sub.add_parser("password-check", help="Check a password against SLES policy")
    p.add_argument("--password", required=True, help="Password to check")
    p.add_argument("--username", default="", help="Username to disallow inside the password")
    p.add_argument("--host", default="", help="Hostname to disallow inside the password")
    p.set_defaults(func=cmd_password_check)

    p = sub.add_parser("serve", help="Launch the web wizard")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5000)
    p.set_defaults(func=cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    configure_logging(DEFAULT_LOG_DIR)
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        _print(f"ERROR: {exc}")
        return 2
    except Exception as exc:  # noqa: BLE001
        _print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
