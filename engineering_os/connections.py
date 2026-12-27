"""Project-scoped MCP setup for registered repository checkouts."""

from __future__ import annotations

import json
import os
import re
import tempfile
import tomllib
from pathlib import Path


SERVER_NAME = "codebase_memory"


def _project_mcp_args(project_name: str) -> list[str]:
    return ["mcp", "--project", project_name]


def _update_codex_mcp_args(text: str, project_name: str) -> str | None:
    """Update only an Open Engine generated Codex MCP table, preserving other settings."""
    table = re.compile(
        rf"(?ms)^(\[mcp_servers\.{re.escape(SERVER_NAME)}\]\s*\n)(.*?)(?=^\[|\Z)"
    )
    match = table.search(text)
    if not match:
        return None
    body = match.group(2)
    try:
        server = tomllib.loads(match.group(0).strip()).get("mcp_servers", {}).get(SERVER_NAME, {})
    except tomllib.TOMLDecodeError:
        return None
    command = server.get("command")
    args = server.get("args", [])
    managed_command = (
        command == "open-engine" and isinstance(args, list) and args[:1] == ["mcp"]
    ) or (
        command == "engos" and isinstance(args, list) and args[:1] == ["mcp"]
    ) or (
        command == "python"
        and isinstance(args, list)
        and (args[:3] == ["-m", "engineering_os.cli", "mcp"] or args[:1] == ["mcp"])
    )
    if not managed_command:
        return None
    desired_args = (
        ["-m", "engineering_os.cli", *_project_mcp_args(project_name)]
        if command == "python"
        else _project_mcp_args(project_name)
    )
    desired_command = "open-engine" if command == "engos" else command
    desired = f"args = {json.dumps(desired_args)}"
    updated_body, count = re.subn(r"(?m)^args\s*=\s*\[[^\]\r\n]*\]\s*$", desired, body, count=1)
    if count == 0:
        command_line = re.search(r"(?m)^command\s*=.*$", body)
        if not command_line:
            return None
        insertion = command_line.end()
        updated_body = body[:insertion] + "\n" + desired + body[insertion:]
    if desired_command != command:
        updated_body = re.sub(
            r"(?m)^command\s*=\s*\"engos\"\s*$",
            'command = "open-engine"',
            updated_body,
            count=1,
        )
    if updated_body == body:
        return text
    return text[:match.start(2)] + updated_body + text[match.end(2):]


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


def connect_repository(root: Path, project_name: str | None = None) -> list[Path]:
    """Add this checkout's local repository MCP server to Codex and OpenCode.

    Existing unrelated settings are preserved. Existing OpenCode JSONC is left
    untouched because the standard library cannot safely merge comments.
    """
    root = root.resolve()
    project_name = project_name or root.name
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

    codex_args = json.dumps(_project_mcp_args(project_name))
    codex_entry = (
        f"\n[mcp_servers.{SERVER_NAME}]\n"
        f"command = {command}\n"
        f"args = {codex_args}\n"
        "startup_timeout_sec = 30\n"
        "enabled = true\n"
    )
    if codex_config.exists():
        existing = codex_config.read_text(encoding="utf-8")
        if SERVER_NAME in existing_servers:
            updated = _update_codex_mcp_args(existing, project_name)
            codex_changed = updated is not None and updated != existing
            if codex_changed:
                _atomic_write(codex_config, updated)
        else:
            _atomic_write(codex_config, existing.rstrip() + "\n" + codex_entry)
            codex_changed = True
    else:
        _atomic_write(codex_config, codex_entry.lstrip())
        codex_changed = True

    if opencode_config.exists():
        config = existing_opencode
        mcp = config.setdefault("mcp", {})
        server = mcp.get(SERVER_NAME)
        server_command = server.get("command") if isinstance(server, dict) else None
        if isinstance(server_command, list) and server_command[:2] in (
            ["open-engine", "mcp"], ["engos", "mcp"]
        ):
            expected = ["open-engine", *_project_mcp_args(project_name)]
            opencode_changed = server_command != expected or server.get("codemode") is not False
            server["command"] = expected
            server["codemode"] = False
            if opencode_changed:
                _atomic_write(opencode_config, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        elif SERVER_NAME in mcp:
            opencode_changed = False
        else:
            mcp[SERVER_NAME] = {
                "type": "local",
                "command": ["open-engine", *_project_mcp_args(project_name)],
                "enabled": True,
                "codemode": False,
            }
            _atomic_write(opencode_config, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
            opencode_changed = True
    else:
        config = {
            "$schema": "https://opencode.ai/config.json",
            "mcp": {
                SERVER_NAME: {
                    "type": "local",
                    "command": ["open-engine", *_project_mcp_args(project_name)],
                    "enabled": True,
                    "codemode": False,
                }
            },
        }
        _atomic_write(opencode_config, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        opencode_changed = True

    return [path for path, changed in ((codex_config, codex_changed), (opencode_config, opencode_changed)) if changed]
