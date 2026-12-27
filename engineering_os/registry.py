"""Persistent local repository registry."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _config_root() -> Path:
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"])
    if os.environ.get("XDG_CONFIG_HOME"):
        return Path(os.environ["XDG_CONFIG_HOME"])
    return Path.home() / ".config"


def config_path() -> Path:
    """Return the Open Engine per-user config path."""
    return _config_root() / "OpenEngine" / "config.json"


def _legacy_config_path() -> Path:
    return _config_root() / "EngineeringOS" / "config.json"


def load() -> dict[str, Any]:
    path = config_path()
    if not path.exists() and _legacy_config_path().exists():
        path = _legacy_config_path()
    if not path.exists():
        return {"version": 1, "repositories": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read Open Engine config at {path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("version") != 1:
        raise RuntimeError(f"Unsupported or invalid Open Engine config at {path}")
    if not isinstance(data.get("repositories"), dict):
        raise RuntimeError(f"Invalid repository registry in {path}")
    return data


def save(data: dict[str, Any]) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, sort_keys=True) + "\n"
    handle, temp_name = tempfile.mkstemp(prefix="config-", suffix=".tmp", dir=path.parent)
    temp = Path(temp_name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def update_index(name: str, state: str, *, output: str = "", started_at: str | None = None) -> None:
    """Persist a small index activity summary for the local dashboard."""
    data = load()
    item = data["repositories"].get(name)
    if item is None:
        raise RuntimeError(f"Repository '{name}' is not registered.")
    current = item.get("last_index", {})
    record = {
        "state": state,
        "output": output[-12000:],
        "started_at": started_at or current.get("started_at"),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if state in ("succeeded", "failed"):
        record["finished_at"] = datetime.now(timezone.utc).isoformat()
    item["last_index"] = record
    save(data)
