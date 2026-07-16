"""QuickDeploy helper: bundle a configuration for unattended deployment."""

from __future__ import annotations

import datetime
from pathlib import Path

from .models import DeploymentConfiguration
from .saveload import _scrub_secrets


def build_quickdeploy_bundle(
    config: DeploymentConfiguration,
    password_keys: list[str],
    save_dir: Path,
) -> Path:
    """Create a QuickDeploy bundle with password placeholders."""
    save_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = save_dir / f"quickdeploy_{timestamp}.json"
    data = config.model_dump()
    data = _scrub_secrets(data)
    data["quickdeploy"] = True
    data["password_keys"] = password_keys
    data["saved_at"] = datetime.datetime.now().isoformat()
    path.write_text(__import__("json").dumps(data, indent=2) + "\n", encoding="utf-8")
    return path
