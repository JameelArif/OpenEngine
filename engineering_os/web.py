"""Local-only dashboard server using the Python standard library."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import uuid
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse
from urllib.error import HTTPError
from urllib.request import urlopen

from . import __version__, registry, sqry as sqry_tool
from .cli import _limit_semantic_rows, codex_executable, indexer_executable, opencode_executable, register_repository
from .connections import connect_repository


_jobs: dict[str, dict[str, Any]] = {}
_jobs_lock = threading.Lock()


def _ollama_status() -> tuple[bool, int, str]:
    """Check configured Ollama availability; this sends no repository content."""
    base_url = os.environ.get("OPENENGINE_OLLAMA_BASE_URL") or os.environ.get("ENGOS_OLLAMA_BASE_URL")
    url = f"{base_url.rstrip('/')}/models" if base_url else "http://127.0.0.1:11434/api/tags"
    try:
        with urlopen(url, timeout=1.0) as response:
            payload = json.loads(response.read())
        if isinstance(payload, dict) and isinstance(payload.get("data"), list):
            models = payload["data"]
        else:
            models = payload.get("models", []) if isinstance(payload, dict) else []
        return True, len(models) if isinstance(models, list) else 0, "reachable"
    except HTTPError as exc:
        return False, 0, f"HTTP {exc.code}"
    except (OSError, TimeoutError, json.JSONDecodeError):
        return False, 0, "connection failed"


def _state() -> dict[str, Any]:
    data = registry.load()
    ollama_running, ollama_models, ollama_detail = _ollama_status()
    repositories = []
    for name, item in sorted(data["repositories"].items(), key=lambda pair: pair[0].casefold()):
        path = Path(item["path"])
        with _jobs_lock:
            recent = [job.copy() for job in _jobs.values() if job["repository"] == name]
        repositories.append({
            "name": name,
            "path": item["path"],
            "available": path.is_dir(),
            "last_job": recent[-1] if recent else item.get("last_index"),
        })
    with _jobs_lock:
        jobs = [job.copy() for job in _jobs.values()]
    return {
        "version": __version__,
        "indexer_available": indexer_executable() is not None,
        "sqry_available": sqry_tool.executable() is not None,
        "opencode_available": opencode_executable() is not None,
        "codex_available": codex_executable() is not None,
        "ollama_running": ollama_running,
        "ollama_model_count": ollama_models,
        "ollama_detail": ollama_detail,
        "git_available": shutil.which("git") is not None,
        "repositories": repositories,
        "jobs": jobs[-8:],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def _start_index(name: str, item: dict[str, Any]) -> dict[str, Any]:
    binary = indexer_executable()
    if not binary:
        raise RuntimeError("Codebase Memory MCP is not installed or is not on PATH.")
    job_id = uuid.uuid4().hex[:10]
    job = {
        "id": job_id,
        "repository": name,
        "engine": "Codebase Memory",
        "state": "running",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "output": "Starting local index…",
    }
    with _jobs_lock:
        _jobs[job_id] = job
    registry.update_index(name, "running", output=job["output"], started_at=job["started_at"])

    def worker() -> None:
        command = [
            binary,
            "cli",
            "--progress",
            "index_repository",
            "--repo-path",
            item["path"],
            "--name",
            name,
            "--mode",
            "moderate",
        ]
        try:
            completed = subprocess.run(
                command,
                check=False,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
            )
            output = (completed.stdout + "\n" + completed.stderr).strip()
            with _jobs_lock:
                current = _jobs[job_id]
                current["state"] = "succeeded" if completed.returncode == 0 else "failed"
                current["exit_code"] = completed.returncode
                current["output"] = output[-12000:] or "Index command finished with no output."
                current["finished_at"] = datetime.now(timezone.utc).isoformat()
            registry.update_index(name, job["state"], output=output, started_at=job["started_at"])
        except OSError as exc:
            with _jobs_lock:
                current = _jobs[job_id]
                current["state"] = "failed"
                current["output"] = str(exc)
                current["finished_at"] = datetime.now(timezone.utc).isoformat()
            registry.update_index(name, "failed", output=str(exc), started_at=job["started_at"])

    threading.Thread(target=worker, name=f"engos-index-{job_id}", daemon=True).start()
    return job


def _start_structural_index(name: str, item: dict[str, Any]) -> dict[str, Any]:
    binary = sqry_tool.executable()
    if not binary:
        raise RuntimeError("sqry is not installed or could not be found.")
    job_id = uuid.uuid4().hex[:10]
    job = {
        "id": job_id,
        "repository": name,
        "engine": "sqry",
        "state": "running",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "output": "Preparing the local symbol index.",
    }
    with _jobs_lock:
        _jobs[job_id] = job

    def worker() -> None:
        try:
            completed = sqry_tool.run_index(binary, Path(item["path"]))
            output = (completed.stdout + "\n" + completed.stderr).strip()
            with _jobs_lock:
                current = _jobs[job_id]
                current["state"] = "succeeded" if completed.returncode == 0 else "failed"
                current["exit_code"] = completed.returncode
                current["output"] = output[-12000:] or "sqry finished with no output."
                current["finished_at"] = datetime.now(timezone.utc).isoformat()
        except OSError as exc:
            with _jobs_lock:
                current = _jobs[job_id]
                current["state"] = "failed"
                current["output"] = str(exc)
                current["finished_at"] = datetime.now(timezone.utc).isoformat()

    threading.Thread(target=worker, name=f"engos-sqry-index-{job_id}", daemon=True).start()
    return job


def _open_coding_workspace(name: str, item: dict[str, Any], agent: str = "opencode") -> dict[str, Any]:
    binary = codex_executable() if agent == "codex" else opencode_executable()
    if not binary:
        label = "Codex CLI" if agent == "codex" else "OpenCode"
        raise RuntimeError(f"{label} is not installed. Run the setup steps in docs/QUICKSTART.md.")
    root = Path(item["path"]).resolve()
    command = [binary] if agent == "codex" else [binary, str(root)]
    if os.name == "nt" and Path(binary).suffix.casefold() in (".cmd", ".bat"):
        command = [
            os.environ.get("COMSPEC", "cmd.exe"),
            "/d",
            "/s",
            "/c",
            subprocess.list2cmdline(command),
        ]
    options: dict[str, Any] = {"cwd": str(root), "close_fds": True}
    if os.name == "nt":
        options["creationflags"] = subprocess.CREATE_NEW_CONSOLE
    else:
        options["start_new_session"] = True
    try:
        process = subprocess.Popen(command, **options)
    except OSError as exc:
        raise RuntimeError(f"Could not open {name} in OpenCode: {exc}") from exc
    return {"name": name, "path": str(root), "agent": agent, "pid": process.pid}


def _query_indexer(tool: str, args: list[str], *, output_limit: int | None = None) -> str:
    binary = indexer_executable()
    if not binary:
        raise RuntimeError("Codebase Memory MCP is not installed or is not on PATH.")
    completed = subprocess.run(
        [binary, "cli", "--quiet", tool, *args, "--format", "json"],
        check=False,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if completed.returncode:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(detail or f"Indexer command failed with exit code {completed.returncode}.")
    try:
        payload = json.loads(completed.stdout)
        if output_limit is not None:
            payload = _limit_semantic_rows(payload, output_limit)
        return json.dumps(payload, ensure_ascii=False, indent=2)
    except json.JSONDecodeError:
        return completed.stdout


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "OpenEngine/0.1"

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise RuntimeError("Invalid Content-Length.") from exc
        if length < 1 or length > 16_384:
            raise RuntimeError("Request body must be between 1 byte and 16 KB.")
        try:
            data = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise RuntimeError("Request body must be valid JSON.") from exc
        if not isinstance(data, dict):
            raise RuntimeError("Request body must be a JSON object.")
        return data

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/state":
            try:
                self._json(200, _state())
            except RuntimeError as exc:
                self._json(500, {"error": str(exc)})
            return
        if path not in ("/", "/index.html"):
            self._json(404, {"error": "Not found."})
            return
        file_path = Path(__file__).with_name("dashboard.html")
        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            body = self._body()
            if path == "/api/repositories":
                name = str(body.get("name", "")).strip()
                requested_path = str(body.get("path", "")).strip()
                if not name or not requested_path:
                    raise RuntimeError("Both repository name and local path are required.")
                root = register_repository(name, requested_path)
                self._json(201, {"name": name, "path": str(root)})
                return
            if path.startswith("/api/repositories/") and path.endswith("/connect"):
                name = unquote(path.removeprefix("/api/repositories/").removesuffix("/connect").strip("/"))
                item = registry.load()["repositories"].get(name)
                if not item:
                    raise RuntimeError(f"Repository '{name}' is not registered.")
                root = Path(item["path"])
                if not root.is_dir():
                    raise RuntimeError(f"Repository path no longer exists: {root}")
                changed = connect_repository(root)
                self._json(200, {"name": name, "configured": True, "changed": [str(p) for p in changed]})
                return
            if path.startswith("/api/repositories/") and path.endswith("/index"):
                name = unquote(path.removeprefix("/api/repositories/").removesuffix("/index").strip("/"))
                item = registry.load()["repositories"].get(name)
                if not item:
                    raise RuntimeError(f"Repository '{name}' is not registered.")
                with _jobs_lock:
                    active = next((j for j in _jobs.values() if j["repository"] == name and j["state"] == "running"), None)
                if active:
                    self._json(202, active.copy())
                    return
                job = _start_index(name, item)
                self._json(202, job)
                return
            if path.startswith("/api/repositories/") and path.endswith("/structural-index"):
                name = unquote(
                    path.removeprefix("/api/repositories/").removesuffix("/structural-index").strip("/")
                )
                item = registry.load()["repositories"].get(name)
                if not item:
                    raise RuntimeError(f"Repository '{name}' is not registered.")
                with _jobs_lock:
                    active = next(
                        (job for job in _jobs.values() if job["repository"] == name and job["state"] == "running"),
                        None,
                    )
                if active:
                    self._json(202, active.copy())
                    return
                job = _start_structural_index(name, item)
                self._json(202, job)
                return
            if path.startswith("/api/repositories/") and (
                path.endswith("/coding-workspace") or path.endswith("/codex-workspace")
            ):
                agent = "codex" if path.endswith("/codex-workspace") else "opencode"
                suffix = "/codex-workspace" if agent == "codex" else "/coding-workspace"
                name = unquote(
                    path.removeprefix("/api/repositories/").removesuffix(suffix).strip("/")
                )
                item = registry.load()["repositories"].get(name)
                if not item:
                    raise RuntimeError(f"Repository '{name}' is not registered.")
                if not Path(item["path"]).is_dir():
                    raise RuntimeError(f"Repository path no longer exists: {item['path']}")
                self._json(202, _open_coding_workspace(name, item, agent))
                return
            if path == "/api/search":
                name = str(body.get("name", "")).strip()
                query = str(body.get("query", "")).strip()
                mode = body.get("mode")
                if mode is None:
                    mode = "semantic" if body.get("semantic") is True else "keyword"
                if not name or not query:
                    raise RuntimeError("Choose a repository and enter a search query.")
                if mode not in ("keyword", "semantic", "structural"):
                    raise RuntimeError("Choose keyword, semantic, or structural search.")
                if name not in registry.load()["repositories"]:
                    raise RuntimeError(f"Repository '{name}' is not registered.")
                if mode == "structural":
                    item = registry.load()["repositories"][name]
                    binary = sqry_tool.executable()
                    if not binary:
                        raise RuntimeError("sqry is not installed or could not be found.")
                    result = sqry_tool.run_query(
                        binary,
                        Path(item["path"]),
                        query,
                        limit=10,
                        timeout=30,
                    )
                    if result.returncode:
                        detail = (result.stderr or result.stdout).strip()
                        raise RuntimeError(detail or f"sqry query failed with exit code {result.returncode}.")
                    self._json(200, {
                        "name": name,
                        "query": query,
                        "mode": mode,
                        "result": result.stdout or "No matches found.",
                    })
                    return
                if mode == "semantic":
                    import re
                    terms = re.findall(r"[\w$.-]+", query, flags=re.UNICODE)
                    if not terms:
                        raise RuntimeError("Semantic search needs at least one word or code identifier.")
                    args = ["--project", name, "--semantic-query", json.dumps(terms, ensure_ascii=False), "--limit", "10"]
                else:
                    args = ["--project", name, "--query", query, "--limit", "10"]
                result = _query_indexer(
                    "search_graph",
                    args,
                    output_limit=10 if mode == "semantic" else None,
                )
                self._json(200, {"name": name, "query": query, "mode": mode, "result": result})
                return
            if path == "/api/architecture":
                name = str(body.get("name", "")).strip()
                if not name or name not in registry.load()["repositories"]:
                    raise RuntimeError("Choose a registered repository first.")
                result = _query_indexer("get_architecture", ["--project", name])
                self._json(200, {"name": name, "result": result})
                return
            self._json(404, {"error": "Not found."})
        except RuntimeError as exc:
            self._json(400, {"error": str(exc)})


def serve(host: str, port: int, *, open_browser: bool = False) -> int:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError("The preview dashboard can only bind to localhost.")
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    address = f"http://127.0.0.1:{port}"
    print(f"Open Engine dashboard: {address}")
    print("Local only. Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping Open Engine dashboard.")
    finally:
        server.server_close()
    return 0
