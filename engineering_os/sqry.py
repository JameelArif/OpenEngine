"""Thin, local adapter for the pinned sqry command-line tool."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def executable() -> str | None:
    """Resolve an explicit override, the workspace pin, or a PATH install."""
    override = os.environ.get("ENGOS_SQRY_BIN")
    if override:
        path = Path(override).expanduser()
        if path.is_file():
            return str(path.resolve())

    workspace_copy = (
        Path(__file__).resolve().parent.parent
        / ".tools"
        / "sqry-v33.0.1"
        / "unpacked"
        / ("sqry.exe" if os.name == "nt" else "sqry")
    )
    if workspace_copy.is_file():
        return str(workspace_copy)
    return shutil.which("sqry")


def index(
    binary: str,
    root: Path,
    *,
    force: bool = False,
    threads: int | None = None,
    add_to_gitignore: bool = False,
) -> int:
    result = run_index(
        binary,
        root,
        force=force,
        threads=threads,
        add_to_gitignore=add_to_gitignore,
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="" if result.stderr.endswith("\n") else "\n")
    return result.returncode


def run_index(
    binary: str,
    root: Path,
    *,
    force: bool = False,
    threads: int | None = None,
    add_to_gitignore: bool = False,
) -> subprocess.CompletedProcess[str]:
    command = [binary, "index"]
    if force:
        command.append("--force")
    if threads is not None:
        command.extend(["--threads", str(threads)])
    if add_to_gitignore:
        command.append("--add-to-gitignore")
    command.append(str(root))
    return subprocess.run(
        command,
        check=False,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


def query(binary: str, root: Path, expression: str, *, limit: int, timeout: int) -> int:
    result = run_query(binary, root, expression, limit=limit, timeout=timeout)
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="" if result.stderr.endswith("\n") else "\n")
    return result.returncode


def run_query(
    binary: str,
    root: Path,
    expression: str,
    *,
    limit: int,
    timeout: int,
) -> subprocess.CompletedProcess[str]:
    index_path = root / ".sqry"
    if not index_path.is_dir():
        raise RuntimeError(
            f"sqry index not found at {index_path}. Build it first with: open-engine structural index <repo>"
        )
    command = [
        binary,
        "query",
        "--limit",
        str(limit),
        "--timeout",
        str(timeout),
        "--validate",
        "warn",
        expression,
        str(root),
    ]
    return subprocess.run(
        command,
        check=False,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
