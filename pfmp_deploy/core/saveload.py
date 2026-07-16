"""Save and load deployment configuration files."""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path
from typing import Any

from .models import DeploymentConfiguration, DeploymentStep


SECRET_KEYS = ("password", "root_password", "secret", "token", "private_key")


def _scrub_secrets(data: Any) -> Any:
    """Recursively remove secret values from a dict/list structure."""
    if isinstance(data, dict):
        return {
            k: "__SECRET__" if k in SECRET_KEYS and isinstance(v, str) else _scrub_secrets(v)
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [_scrub_secrets(item) for item in data]
    return data


def _generate_timestamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def get_step_config_path(step: DeploymentStep, base_dir: Path) -> Path:
    """Return a path for a per-step configuration save file."""
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / f"{step.value}Configuration_{_generate_timestamp()}.json"


def get_unified_config_path(base_dir: Path) -> Path:
    """Return a path for a unified deployment configuration save file."""
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / f"deployConfiguration_{_generate_timestamp()}.json"


def save_per_step_config(
    config: DeploymentConfiguration, step: DeploymentStep, base_dir: Path
) -> Path:
    """Save a per-step configuration file (secrets scrubbed)."""
    path = get_step_config_path(step, base_dir)
    data = json.loads(config.model_dump_json())
    data = _scrub_secrets(data)
    data["step"] = step.value
    data["saved_at"] = datetime.datetime.now().isoformat()
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def save_unified_config(config: DeploymentConfiguration, base_dir: Path) -> Path:
    """Save a unified deployment configuration (secrets scrubbed)."""
    path = get_unified_config_path(base_dir)
    data = json.loads(config.model_dump_json())
    data = _scrub_secrets(data)
    data["saved_at"] = datetime.datetime.now().isoformat()
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def load_config(path: Path, base_dir: Path | None = None) -> DeploymentConfiguration:
    """Load a deployment configuration from JSON."""
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return DeploymentConfiguration(**data)


def save_quickdeploy_bundle(
    config: DeploymentConfiguration,
    passwords: dict[str, str],
    base_dir: Path,
) -> Path:
    """Save a QuickDeploy bundle: configuration + password placeholders."""
    path = base_dir / f"quickdeploy_{_generate_timestamp()}.json"
    data = json.loads(config.model_dump_json())
    data = _scrub_secrets(data)
    data["quickdeploy"] = True
    data["password_keys"] = list(passwords.keys())
    data["saved_at"] = datetime.datetime.now().isoformat()
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def merge_quickdeploy_passwords(config: DeploymentConfiguration, passwords: dict[str, str]) -> DeploymentConfiguration:
    """Apply user-provided passwords to a loaded QuickDeploy config."""
    data = json.loads(config.model_dump_json())
    # Simple path-based merging for known password keys
    for key, value in passwords.items():
        parts = key.split(".")
        target = data
        for part in parts[:-1]:
            target = target[part]
        target[parts[-1]] = value
    return DeploymentConfiguration(**data)
