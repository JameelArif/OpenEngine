"""Small, dependency-free Open Engine command line."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence
from urllib.error import HTTPError
from urllib.request import urlopen

from . import __version__
from . import registry
from . import sqry as sqry_tool
from .connections import connect_repository


def _run(args: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            args,
            check=False,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=capture,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Required command was not found: {args[0]}") from exc


def indexer_executable() -> str | None:
    """Resolve a pinned workspace copy, an explicit override, or PATH install."""
    override = os.environ.get("ENGOS_CBM_BIN")
    if override:
        path = Path(override).expanduser()
        if path.is_file():
            return str(path.resolve())
    workspace_copy = (
        Path(__file__).resolve().parent.parent
        / ".tools"
        / "codebase-memory-mcp-v0.13.0"
        / "portable"
        / ("codebase-memory-mcp.exe" if os.name == "nt" else "codebase-memory-mcp")
    )
    if workspace_copy.is_file():
        return str(workspace_copy)
    return shutil.which("codebase-memory-mcp")


def opencode_executable() -> str | None:
    """Resolve an explicitly selected, workspace-pinned, or PATH OpenCode binary."""
    override = os.environ.get("ENGOS_OPENCODE_BIN")
    if override:
        path = Path(override).expanduser()
        if path.is_file():
            return str(path.resolve())
    workspace_copy = (
        Path(__file__).resolve().parent.parent
        / ".tools"
        / "opencode-v2.6.7"
        / "cli"
        / ("opencode.exe" if os.name == "nt" else "opencode")
    )
    if workspace_copy.is_file():
        return str(workspace_copy)
    return shutil.which("opencode")


def codex_executable() -> str | None:
    """Resolve an optional Codex CLI override or the user's installed CLI."""
    override = os.environ.get("ENGOS_CODEX_BIN")
    if override:
        path = Path(override).expanduser()
        if path.is_file():
            return str(path.resolve())
    return shutil.which("codex")


def ollama_status() -> tuple[bool, list[str], str]:
    """Inspect a configured remote or local Ollama model list, without source data."""
    base_url = os.environ.get("OPENENGINE_OLLAMA_BASE_URL") or os.environ.get("ENGOS_OLLAMA_BASE_URL")
    url = f"{base_url.rstrip('/')}/models" if base_url else "http://127.0.0.1:11434/api/tags"
    try:
        with urlopen(url, timeout=1.5) as response:
            payload = json.loads(response.read())
        if isinstance(payload, dict) and isinstance(payload.get("data"), list):
            models = payload["data"]
            names = [str(model.get("id", "")) for model in models if isinstance(model, dict)]
        else:
            models = payload.get("models", []) if isinstance(payload, dict) else []
            names = [str(model.get("name", "")) for model in models if isinstance(model, dict)]
        return True, [name for name in names if name], "reachable"
    except HTTPError as exc:
        return False, [], f"HTTP {exc.code}"
    except (OSError, TimeoutError, json.JSONDecodeError):
        return False, [], "connection failed"


def _login_status(command: str, *args: str) -> tuple[bool, str]:
    candidate = Path(command).expanduser()
    executable = str(candidate.resolve()) if candidate.is_file() else shutil.which(command)
    if not executable:
        return False, "not installed"
    try:
        result = subprocess.run(
            [executable, *args],
            check=False,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False, "status unavailable"
    output = (result.stdout + "\n" + result.stderr).strip()
    if result.returncode == 0 and output and "no authenticated integrations" not in output.casefold():
        return True, "signed in"
    return False, "sign-in needed"


def _repo(data: dict, name: str) -> dict:
    item = data["repositories"].get(name)
    if item is None:
        raise RuntimeError(f"Repository '{name}' is not registered. Run: open-engine repo add {name} <path>")
    path = Path(item["path"])
    if not path.is_dir():
        raise RuntimeError(f"Repository path no longer exists: {path}")
    return item


def cmd_doctor(_: argparse.Namespace) -> int:
    print(f"Open Engine {__version__}")
    print(f"Config: {registry.config_path()}")
    missing = []
    for command in ("git", "codebase-memory-mcp"):
        available = indexer_executable() if command == "codebase-memory-mcp" else shutil.which(command)
        print(f"{'OK' if available else 'MISSING'}  {command}" + (f"  ({available})" if available else ""))
        if not available:
            missing.append(command)
    sqry_binary = sqry_tool.executable()
    print(f"{'OK' if sqry_binary else 'OPTIONAL MISSING'}  sqry" + (f"  ({sqry_binary})" if sqry_binary else ""))
    opencode_binary = opencode_executable()
    print(f"{'OK' if opencode_binary else 'OPTIONAL MISSING'}  OpenCode" + (f"  ({opencode_binary})" if opencode_binary else ""))
    codex_binary = codex_executable()
    codex_logged_in, codex_state = _login_status(codex_binary or "codex", "login", "status")
    print(f"{'READY' if codex_logged_in else 'OPTIONAL'}  Codex CLI  ({codex_state})")
    if codex_binary and not codex_logged_in:
        print("      Sign in with: codex login")
    ollama_running, ollama_models, ollama_detail = ollama_status()
    remote_ollama = bool(os.environ.get("OPENENGINE_OLLAMA_BASE_URL") or os.environ.get("ENGOS_OLLAMA_BASE_URL"))
    ollama_state = (
        f"{'reachable' if remote_ollama else 'running'}, {len(ollama_models)} model(s)"
        if ollama_running else ("remote endpoint unavailable" if remote_ollama else "not running on this computer")
    )
    print(f"{'OK' if ollama_running and ollama_models else 'OPTIONAL'}  Ollama  ({ollama_state})")
    if not ollama_running:
        if remote_ollama:
            print(f"      Endpoint check: {ollama_detail}. Check Tailscale access and the GPU host's Serve configuration.")
        else:
            print("      Start Ollama locally or set OPENENGINE_OLLAMA_BASE_URL for a remote endpoint.")
    if opencode_binary:
        opencode_logged_in, opencode_state = _login_status(opencode_binary, "auth", "list")
        if opencode_logged_in:
            print(f"READY  OpenCode hosted provider sign-in  ({opencode_state})")
        elif ollama_running and ollama_models:
            print("OK  OpenCode hosted provider sign-in  (not needed; remote Ollama is available)")
        else:
            print(f"OPTIONAL  OpenCode hosted provider sign-in  ({opencode_state})")
            print("      Open OpenCode and run /connect to sign in with a provider.")
    if "git" in missing:
        print("Install Git, then run this command again.", file=sys.stderr)
        return 1
    if "codebase-memory-mcp" in missing:
        print("Install Codebase Memory MCP using its official instructions to enable repository indexing.")
        return 2
    return 0


def cmd_repo_add(args: argparse.Namespace) -> int:
    root = register_repository(args.name, args.path)
    print(f"Registered {args.name} -> {root}")
    print(f"Local config: {registry.config_path()}")
    return 0


def register_repository(name: str, requested_path: str) -> Path:
    path = Path(requested_path).expanduser().resolve()
    if not path.is_dir():
        raise RuntimeError(f"Not a directory: {path}")
    result = _run(["git", "-C", str(path), "rev-parse", "--show-toplevel"], capture=True)
    if result.returncode:
        raise RuntimeError(f"Not inside a Git repository: {path}")
    root = Path(result.stdout.strip()).resolve()
    data = registry.load()
    old = data["repositories"].get(name)
    if old:
        if Path(old["path"]).resolve() == root:
            return root
        raise RuntimeError(f"'{name}' is already registered. Remove it first or choose another name.")
    for existing_name, item in data["repositories"].items():
        if Path(item["path"]).resolve() == root:
            raise RuntimeError(f"This checkout is already registered as '{existing_name}'.")
    data["repositories"][name] = {
        "path": str(root),
        "added_at": datetime.now(timezone.utc).isoformat(),
    }
    registry.save(data)
    return root


def cmd_repo_list(_: argparse.Namespace) -> int:
    data = registry.load()
    repos = data["repositories"]
    if not repos:
        print("No repositories registered. Add one with: open-engine repo add <name> <path>")
        return 0
    for name, item in sorted(repos.items(), key=lambda pair: pair[0].casefold()):
        path = Path(item["path"])
        state = "available" if path.is_dir() else "missing"
        print(f"{name}\t{state}\t{path}")
    return 0


def cmd_repo_remove(args: argparse.Namespace) -> int:
    data = registry.load()
    if args.name not in data["repositories"]:
        raise RuntimeError(f"Repository '{args.name}' is not registered.")
    del data["repositories"][args.name]
    registry.save(data)
    print(f"Removed '{args.name}' from the Open Engine registry. Source files and index data were left untouched.")
    return 0


def cmd_connect(args: argparse.Namespace) -> int:
    """Enable project-scoped repository context in Codex and OpenCode."""
    item = _repo(registry.load(), args.name)
    root = Path(item["path"]).resolve()
    changed = connect_repository(root, args.name)
    if changed:
        print("Connected repository context for Codex and OpenCode:")
        for path in changed:
            print(f"  {path}")
    else:
        print(f"Codex and OpenCode already have Open Engine context configured for {args.name}.")
    print("Trust this checkout in Codex, then restart the coding session to load its MCP tools.")
    print("In OpenCode, reopen the checkout. Sign in or select a model separately in that agent.")
    return 0


def cmd_work(args: argparse.Namespace) -> int:
    """Open a registered checkout in the user's configured OpenCode workspace."""
    item = _repo(registry.load(), args.name)
    binary = opencode_executable()
    if not binary:
        raise RuntimeError("OpenCode is not installed. Run the OpenCode setup instructions in docs/QUICKSTART.md.")
    root = Path(item["path"]).resolve()
    command = [binary, str(root)]
    if os.name == "nt" and Path(binary).suffix.casefold() in (".cmd", ".bat"):
        command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", subprocess.list2cmdline(command)]
    try:
        return subprocess.run(command, cwd=root, check=False).returncode
    except FileNotFoundError as exc:
        raise RuntimeError(f"OpenCode could not be started: {exc}") from exc


def cmd_codex(args: argparse.Namespace) -> int:
    """Launch the Codex CLI in a registered repository checkout."""
    item = _repo(registry.load(), args.name)
    binary = codex_executable()
    if not binary:
        raise RuntimeError("Codex CLI is not installed. Install it and sign in, then run open-engine doctor.")
    root = Path(item["path"]).resolve()
    command = [binary]
    if os.name == "nt" and Path(binary).suffix.casefold() in (".cmd", ".bat"):
        command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", subprocess.list2cmdline(command)]
    try:
        return subprocess.run(command, cwd=root, check=False).returncode
    except FileNotFoundError as exc:
        raise RuntimeError(f"Codex CLI could not be started: {exc}") from exc


def cmd_index(args: argparse.Namespace) -> int:
    item = _repo(registry.load(), args.name)
    binary = indexer_executable()
    if not binary:
        raise RuntimeError("Codebase Memory MCP is not installed or is not on PATH. Run: open-engine doctor")
    started_at = datetime.now(timezone.utc).isoformat()
    registry.update_index(args.name, "running", output="Index command is running.", started_at=started_at)
    command = [
        binary,
        "cli",
        "--progress",
        "index_repository",
        "--repo-path",
        item["path"],
        "--name",
        args.name,
        "--mode",
        args.mode,
    ]
    result = _run(command)
    registry.update_index(
        args.name,
        "succeeded" if result.returncode == 0 else "failed",
        output="Index completed." if result.returncode == 0 else "Index failed; see command output.",
        started_at=started_at,
    )
    return result.returncode


def cmd_structural_index(args: argparse.Namespace) -> int:
    item = _repo(registry.load(), args.name)
    binary = sqry_tool.executable()
    if not binary:
        raise RuntimeError("sqry is unavailable. Install it or set ENGOS_SQRY_BIN.")
    print(f"Building sqry index for {args.name} at {item['path']}")
    print("sqry rebuilds the whole graph; this operation may take time on a large repository.")
    return sqry_tool.index(
        binary,
        Path(item["path"]),
        force=args.force,
        threads=args.threads,
        add_to_gitignore=args.add_to_gitignore,
    )


def cmd_structural_status(args: argparse.Namespace) -> int:
    item = _repo(registry.load(), args.name)
    binary = sqry_tool.executable()
    if not binary:
        raise RuntimeError("sqry is unavailable. Install it or set ENGOS_SQRY_BIN.")
    result = _run([binary, "index", "--status", "--json", item["path"]], capture=True)
    if result.stdout:
        try:
            print(json.dumps(json.loads(result.stdout), indent=2, ensure_ascii=False))
        except json.JSONDecodeError:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="" if result.stderr.endswith("\n") else "\n")
    return result.returncode


def cmd_structural_query(args: argparse.Namespace) -> int:
    item = _repo(registry.load(), args.name)
    binary = sqry_tool.executable()
    if not binary:
        raise RuntimeError("sqry is unavailable. Install it or set ENGOS_SQRY_BIN.")
    return sqry_tool.query(
        binary,
        Path(item["path"]),
        args.expression,
        limit=args.limit,
        timeout=args.timeout,
    )


def cmd_status(args: argparse.Namespace) -> int:
    item = _repo(registry.load(), args.name)
    binary = indexer_executable()
    if not binary:
        raise RuntimeError("Codebase Memory MCP is not installed or is not on PATH. Run: open-engine doctor")
    result = _run(
        [binary, "cli", "--quiet", "index_status", "--project", args.name, "--format", "json"],
        capture=True,
    )
    if result.stdout:
        try:
            print(json.dumps(json.loads(result.stdout), indent=2))
        except json.JSONDecodeError:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="" if result.stderr.endswith("\n") else "\n")
    if result.returncode:
        return result.returncode
    print(f"Repository: {args.name} ({item['path']})")
    return 0


def _indexer_command(
    name: str,
    tool: str,
    tool_args: list[str],
    *,
    output_limit: int | None = None,
) -> int:
    binary = indexer_executable()
    if not binary:
        raise RuntimeError("Codebase Memory MCP is not installed or is not on PATH. Run: open-engine doctor")
    result = _run([binary, "cli", "--quiet", tool, *tool_args, "--format", "json"], capture=True)
    if result.stdout:
        try:
            payload = json.loads(result.stdout)
            if output_limit is not None:
                payload = _limit_semantic_rows(payload, output_limit)
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        except json.JSONDecodeError:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="" if result.stderr.endswith("\n") else "\n")
    if result.returncode:
        return result.returncode
    print(f"Repository: {name}")
    return 0


def _limit_semantic_rows(payload: object, output_limit: int) -> object:
    """Cap CBM semantic rows while keeping pagination metadata consistent."""
    if not isinstance(payload, dict) or output_limit < 1:
        return payload
    semantic = payload.get("semantic")
    if not isinstance(semantic, dict) or not isinstance(semantic.get("rows"), list):
        return payload
    rows = semantic["rows"]
    original_count = len(rows)
    semantic["rows"] = rows[:output_limit]
    returned = len(semantic["rows"])
    has_more = bool(payload.get("has_more") or original_count > returned)
    payload["semantic_returned"] = returned
    payload["semantic_has_more"] = has_more
    payload["semantic_next_offset"] = returned if has_more else None
    payload["returned"] = returned
    payload["count"] = returned
    payload["has_more"] = has_more
    payload["next_offset"] = returned if has_more else None
    payload["truncated"] = bool(payload.get("truncated") or original_count > returned)
    payload["engos_result_limit"] = output_limit
    if original_count > returned:
        payload["truncation_reason"] = "engos_result_limit"
    return payload


def cmd_search(args: argparse.Namespace) -> int:
    _repo(registry.load(), args.name)
    if args.semantic:
        # CBM's bundled code embedding search expects a list of individual tokens.
        terms = re.findall(r"[\w$.-]+", args.query, flags=re.UNICODE)
        if not terms:
            raise RuntimeError("Semantic search needs at least one word or code identifier.")
        tool_args = [
            "--project", args.name,
            "--semantic-query", json.dumps(terms, ensure_ascii=False),
            "--limit", str(args.limit),
        ]
    else:
        tool_args = [
            "--project", args.name,
            "--query", args.query,
            "--limit", str(args.limit),
        ]
    return _indexer_command(
        args.name,
        "search_graph",
        tool_args,
        output_limit=args.limit if args.semantic else None,
    )


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def _sqry_timeout(value: str) -> int:
    parsed = _positive_int(value)
    if parsed > 30:
        raise argparse.ArgumentTypeError("must be between 1 and 30 seconds")
    return parsed


def cmd_architecture(args: argparse.Namespace) -> int:
    _repo(registry.load(), args.name)
    tool_args = ["--project", args.name]
    if args.aspects:
        tool_args.extend(["--aspects", json.dumps(args.aspects)])
    return _indexer_command(args.name, "get_architecture", tool_args)


def cmd_trace(args: argparse.Namespace) -> int:
    _repo(registry.load(), args.name)
    tool_args = [
        "--project", args.name,
        "--function-name", args.function,
        "--direction", args.direction,
        "--depth", str(args.depth),
    ]
    return _indexer_command(args.name, "trace_path", tool_args)


def cmd_serve(args: argparse.Namespace) -> int:
    from .web import serve

    return serve(args.host, args.port, open_browser=args.open_browser)


def cmd_explore(args: argparse.Namespace) -> int:
    binary = indexer_executable()
    if not binary:
        raise RuntimeError("Codebase Memory MCP is not installed or is not on PATH. Run: open-engine doctor")
    command = [binary, "daemon", "start", f"--port={args.port}"]
    if args.open_browser:
        command.append("--open")
    return _run(command).returncode


_PROJECT_SCOPED_MCP_TOOLS = frozenset(
    {
        "index_repository",
        "search_graph",
        "query_graph",
        "trace_path",
        "get_code_snippet",
        "get_file_outline",
        "get_graph_schema",
        "compare_graphs",
        "get_architecture",
        "search_code",
        "delete_project",
        "index_status",
        "check_index_coverage",
        "detect_changes",
        "manage_adr",
        "ingest_traces",
    }
)


def _inject_mcp_project(message: object, project_name: str) -> bool:
    """Fill Codebase Memory's required project argument for a connected checkout."""
    if isinstance(message, list):
        changed = False
        for item in message:
            changed = _inject_mcp_project(item, project_name) or changed
        return changed
    if not isinstance(message, dict) or message.get("method") != "tools/call":
        return False
    params = message.get("params")
    if not isinstance(params, dict) or params.get("name") not in _PROJECT_SCOPED_MCP_TOOLS:
        return False
    arguments = params.get("arguments")
    if not isinstance(arguments, dict):
        arguments = {}
        params["arguments"] = arguments
    if arguments.get("project") == project_name:
        return False
    arguments["project"] = project_name
    return True


def _proxy_mcp_stdio(binary: str, project_name: str | None) -> int:
    """Forward MCP stdio to Codebase Memory, filling its checkout project when needed."""
    try:
        child = subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    except OSError as exc:
        raise RuntimeError(f"Could not start Codebase Memory MCP: {exc}") from exc
    assert child.stdin is not None and child.stdout is not None
    def forward_output() -> None:
        try:
            for line in child.stdout:
                sys.stdout.buffer.write(line)
                sys.stdout.buffer.flush()
        except (BrokenPipeError, OSError):
            pass

    output_thread = threading.Thread(target=forward_output, name="open-engine-mcp-output", daemon=True)
    output_thread.start()
    try:
        for line in sys.stdin.buffer:
            forwarded = line
            if project_name and line.strip():
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    message = None
                if project_name and _inject_mcp_project(message, project_name):
                    forwarded = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
            child.stdin.write(forwarded)
            child.stdin.flush()
    except (BrokenPipeError, OSError):
        pass
    finally:
        try:
            child.stdin.close()
        except OSError:
            pass
    output_thread.join(timeout=5)
    return child.wait()


def cmd_mcp(args: argparse.Namespace) -> int:
    """Launch Codebase Memory MCP with an optional checkout-specific default project."""
    binary = indexer_executable()
    if not binary:
        raise RuntimeError("Codebase Memory MCP is not installed or is not on PATH. Run: open-engine doctor")
    return _proxy_mcp_stdio(binary, args.project)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="open-engine", description="Local-first Open Engine workspace")
    parser.add_argument("--version", action="version", version=f"Open Engine {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    doctor = commands.add_parser("doctor", help="check local prerequisites")
    doctor.set_defaults(handler=cmd_doctor)

    repo = commands.add_parser("repo", help="manage local repository checkouts")
    repo_commands = repo.add_subparsers(dest="repo_command", required=True)
    add = repo_commands.add_parser("add", help="register a Git checkout")
    add.add_argument("name", help="short local name, unique on this machine")
    add.add_argument("path", help="path to a Git checkout")
    add.set_defaults(handler=cmd_repo_add)
    listing = repo_commands.add_parser("list", help="list registered checkouts")
    listing.set_defaults(handler=cmd_repo_list)
    remove = repo_commands.add_parser("remove", help="remove a checkout from this registry")
    remove.add_argument("name")
    remove.set_defaults(handler=cmd_repo_remove)

    connect = commands.add_parser("connect", help="connect a repository to Codex and OpenCode context tools")
    connect.add_argument("name", help="registered repository name")
    connect.set_defaults(handler=cmd_connect)

    work = commands.add_parser("work", help="open a registered checkout in OpenCode")
    work.add_argument("name", help="registered repository name")
    work.set_defaults(handler=cmd_work)

    codex = commands.add_parser("codex", help="open the Codex CLI in a registered repository")
    codex.add_argument("name", help="registered repository name")
    codex.set_defaults(handler=cmd_codex)

    index = commands.add_parser("index", help="build or refresh a repository intelligence graph")
    index.add_argument("name")
    index.add_argument(
        "--mode",
        choices=("moderate", "full", "fast"),
        default="moderate",
        help="index filtered repository content and semantic vectors (default: moderate)",
    )
    index.set_defaults(handler=cmd_index)

    structural = commands.add_parser(
        "structural",
        help="index or query a repository with the local sqry structural graph",
    )
    structural_commands = structural.add_subparsers(dest="structural_command", required=True)
    structural_index = structural_commands.add_parser("index", help="build or rebuild a sqry graph")
    structural_index.add_argument("name", help="registered repository name")
    structural_index.add_argument("--force", action="store_true", help="rebuild the entire existing graph")
    structural_index.add_argument("--threads", type=_positive_int, help="worker count; sqry chooses automatically by default")
    structural_index.add_argument(
        "--add-to-gitignore",
        action="store_true",
        help="ask sqry to add its .sqry index directory to the repository .gitignore",
    )
    structural_index.set_defaults(handler=cmd_structural_index)
    structural_status = structural_commands.add_parser("status", help="show sqry index coverage and freshness")
    structural_status.add_argument("name", help="registered repository name")
    structural_status.set_defaults(handler=cmd_structural_status)
    structural_query = structural_commands.add_parser("query", help="run a sqry structural query")
    structural_query.add_argument("name", help="registered repository name")
    structural_query.add_argument("expression", help="sqry query expression, such as 'kind:method AND name:include_router'")
    structural_query.add_argument("--limit", type=_positive_int, default=20, help="maximum results (default: 20)")
    structural_query.add_argument("--timeout", type=_sqry_timeout, default=30, help="query timeout in seconds (maximum: 30)")
    structural_query.set_defaults(handler=cmd_structural_query)

    status = commands.add_parser("status", help="show repository index status")
    status.add_argument("name")
    status.set_defaults(handler=cmd_status)

    search = commands.add_parser("search", help="search indexed source and symbols")
    search.add_argument("name", help="registered repository name")
    search.add_argument("query", help="words, symbols, or a short description")
    search.add_argument("--semantic", action="store_true", help="search using the indexer's bundled code embeddings")
    search.add_argument("--limit", type=_positive_int, default=10, help="maximum results (default: 10)")
    search.set_defaults(handler=cmd_search)

    architecture = commands.add_parser("architecture", help="show the indexed repository structure")
    architecture.add_argument("name")
    architecture.add_argument("--aspects", nargs="+", help="optional indexer aspects, such as structure dependencies routes")
    architecture.set_defaults(handler=cmd_architecture)

    trace = commands.add_parser("trace", help="trace indexed callers or callees for a function")
    trace.add_argument("name")
    trace.add_argument("function")
    trace.add_argument("--direction", choices=("inbound", "outbound", "both"), default="both")
    trace.add_argument("--depth", type=int, choices=range(1, 16), default=3)
    trace.set_defaults(handler=cmd_trace)

    serve_parser = commands.add_parser("serve", help="run the local Open Engine dashboard")
    serve_parser.add_argument("--host", default="127.0.0.1", help="bind address (localhost only by default)")
    serve_parser.add_argument("--port", type=int, default=8765)
    serve_parser.add_argument("--open", dest="open_browser", action="store_true", help="open the dashboard in a browser")
    serve_parser.set_defaults(handler=cmd_serve)

    explore = commands.add_parser("explore", help="start Codebase Memory MCP's repository explorer")
    explore.add_argument("--port", type=int, default=9749)
    explore.add_argument("--open", dest="open_browser", action="store_true", help="open CBM Lens in a browser")
    explore.set_defaults(handler=cmd_explore)

    mcp = commands.add_parser("mcp", help="start repository context tools over stdio")
    mcp.add_argument("--project", help="registered project name to fill automatically in context-tool calls")
    mcp.set_defaults(handler=cmd_mcp)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except RuntimeError as exc:
        print(f"open-engine: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
