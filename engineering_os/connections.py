"""Project-scoped MCP setup for registered repository checkouts."""

from __future__ import annotations

import json
import os
import tempfile
import tomllib
from pathlib import Path


SERVER_NAME = "codebase_memory"


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary_name = tempfile.mkstemp(prefix=f"{path.name}-", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def connect_repository(root: Path) -> list[Path]:
    """Add this checkout's local repository MCP server to Codex and OpenCode.

    Existing unrelated settings are preserved. Existing OpenCode JSONC is left
    untouched because the standard library cannot safely merge comments.
    """
    root = root.resolve()
    command = json.dumps("open-engine")
    codex_config = root / ".codex" / "config.toml"
    opencode_config = root / ".opencode" / "opencode.json"
    opencode_jsonc = root / "opencode.jsonc"
    root_json = root / "opencode.json"
    if opencode_jsonc.exists() or root_json.exists():
        raise RuntimeError(
            "An OpenCode project config already exists. Merge the Open Engine MCP entry into it, then run `open-engine connect` again."
        )
    if codex_config.exists():
        existing_codex = codex_config.read_text(encoding="utf-8")
        try:
            parsed_codex = tomllib.loads(existing_codex)
        except tomllib.TOMLDecodeError as exc:
            raise RuntimeError(f"Cannot safely update {codex_config}: {exc}") from exc
        existing_servers = parsed_codex.get("mcp_servers", {})
        if not isinstance(existing_servers, dict):
            raise RuntimeError(f"Cannot safely update {codex_config}: `mcp_servers` must be a table.")
    if opencode_config.exists():
        try:
            existing_opencode = json.loads(opencode_config.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Cannot safely update {opencode_config}: {exc}") from exc
        if not isinstance(existing_opencode, dict):
            raise RuntimeError(f"Cannot safely update {opencode_config}: expected a JSON object.")
        existing_mcp = existing_opencode.get("mcp", {})
        if not isinstance(existing_mcp, dict):
            raise RuntimeError(f"Cannot safely update {opencode_config}: `mcp` must be an object.")

    codex_entry = (
        f"\n[mcp_servers.{SERVER_NAME}]\n"
        f"command = {command}\n"
        'args = ["mcp"]\n'
        "startup_timeout_sec = 30\n"
        "enabled = true\n"
    )
    if codex_config.exists():
        existing = codex_config.read_text(encoding="utf-8")
        if SERVER_NAME in existing_servers:
            codex_changed = False
        else:
            _atomic_write(codex_config, existing.rstrip() + "\n" + codex_entry)
            codex_changed = True
    else:
        _atomic_write(codex_config, codex_entry.lstrip())
        codex_changed = True

    if opencode_config.exists():
        config = existing_opencode
        mcp = config.setdefault("mcp", {})
        if SERVER_NAME in mcp:
            opencode_changed = False
        else:
            mcp[SERVER_NAME] = {
                "type": "local",
                "command": ["open-engine", "mcp"],
                "enabled": True,
            }
            _atomic_write(opencode_config, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
            opencode_changed = True
    else:
        config = {
            "$schema": "https://opencode.ai/config.json",
            "mcp": {
                SERVER_NAME: {
                    "type": "local",
                    "command": ["open-engine", "mcp"],
                    "enabled": True,
                }
            },
        }
        _atomic_write(opencode_config, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        opencode_changed = True

    return [path for path, changed in ((codex_config, codex_changed), (opencode_config, opencode_changed)) if changed]
