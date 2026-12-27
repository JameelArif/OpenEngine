from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from engineering_os.cli import _limit_semantic_rows, _positive_int, _sqry_timeout, cmd_codex, cmd_work
from engineering_os.connections import connect_repository
from engineering_os import sqry
from engineering_os.web import _open_coding_workspace


class SearchOutputLimitTests(unittest.TestCase):
    def test_caps_rows_and_updates_pagination_without_losing_total(self) -> None:
        payload = {
            "semantic_total": 51,
            "semantic_total_relation": "gte",
            "semantic_returned": 50,
            "semantic_has_more": True,
            "semantic_next_offset": 50,
            "semantic": {"cols": ["file"], "rows": [[f"file-{n}.py"] for n in range(50)]},
            "total": 51,
            "returned": 50,
            "count": 50,
            "has_more": True,
            "next_offset": 50,
        }

        result = _limit_semantic_rows(payload, 5)

        self.assertEqual(len(result["semantic"]["rows"]), 5)
        self.assertEqual(result["semantic_total"], 51)
        self.assertEqual(result["semantic_returned"], 5)
        self.assertEqual(result["returned"], 5)
        self.assertEqual(result["count"], 5)
        self.assertTrue(result["semantic_has_more"])
        self.assertEqual(result["semantic_next_offset"], 5)
        self.assertEqual(result["engos_result_limit"], 5)
        self.assertEqual(result["truncation_reason"], "engos_result_limit")

    def test_leaves_non_semantic_payload_unchanged(self) -> None:
        payload = {"rows": [["source.py"]], "returned": 1}
        self.assertIs(_limit_semantic_rows(payload, 1), payload)
        self.assertEqual(payload, {"rows": [["source.py"]], "returned": 1})


class SearchArgumentTests(unittest.TestCase):
    def test_positive_result_limit(self) -> None:
        self.assertEqual(_positive_int("7"), 7)
        for value in ("0", "-1", "nope"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                _positive_int(value)

    def test_sqry_timeout_is_bounded_by_tool_limit(self) -> None:
        self.assertEqual(_sqry_timeout("30"), 30)
        for value in ("0", "31", "x"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                _sqry_timeout(value)


class OpenCodeWorkspaceTests(unittest.TestCase):
    def test_work_starts_opencode_in_the_registered_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            item = {"path": str(root)}
            args = argparse.Namespace(name="demo")
            with (
                patch("engineering_os.cli.registry.load", return_value={"repositories": {"demo": item}}),
                patch("engineering_os.cli.opencode_executable", return_value="opencode.exe"),
                patch("engineering_os.cli.subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run,
            ):
                self.assertEqual(cmd_work(args), 0)
            run.assert_called_once_with(["opencode.exe", str(root)], cwd=root, check=False)

    def test_codex_starts_in_the_registered_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            item = {"path": str(root)}
            args = argparse.Namespace(name="demo")
            with (
                patch("engineering_os.cli.registry.load", return_value={"repositories": {"demo": item}}),
                patch("engineering_os.cli.codex_executable", return_value="codex.exe"),
                patch("engineering_os.cli.subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run,
            ):
                self.assertEqual(cmd_codex(args), 0)
            run.assert_called_once_with(["codex.exe"], cwd=root, check=False)

    def test_work_explains_when_opencode_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            args = argparse.Namespace(name="demo")
            with (
                patch("engineering_os.cli.registry.load", return_value={"repositories": {"demo": {"path": directory}}}),
                patch("engineering_os.cli.opencode_executable", return_value=None),
                self.assertRaisesRegex(RuntimeError, "OpenCode is not installed"),
            ):
                cmd_work(args)

    def test_dashboard_launches_opencode_at_the_registered_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            process = SimpleNamespace(pid=42)
            with (
                patch("engineering_os.web.opencode_executable", return_value="opencode.exe"),
                patch("engineering_os.web.subprocess.Popen", return_value=process) as start,
            ):
                result = _open_coding_workspace("demo", {"path": str(root)})
            self.assertEqual(result, {"name": "demo", "path": str(root), "agent": "opencode", "pid": 42})
            self.assertEqual(start.call_args.args[0], ["opencode.exe", str(root)])
            self.assertEqual(start.call_args.kwargs["cwd"], str(root))

    def test_dashboard_launches_codex_at_the_registered_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            process = SimpleNamespace(pid=43)
            with (
                patch("engineering_os.web.codex_executable", return_value="codex.exe"),
                patch("engineering_os.web.subprocess.Popen", return_value=process) as start,
            ):
                result = _open_coding_workspace("demo", {"path": str(root)}, "codex")
            self.assertEqual(result, {"name": "demo", "path": str(root), "agent": "codex", "pid": 43})
            self.assertEqual(start.call_args.args[0], ["codex.exe"])
            self.assertEqual(start.call_args.kwargs["cwd"], str(root))


class SqryAdapterTests(unittest.TestCase):
    def test_query_requires_a_prebuilt_index(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("engineering_os.sqry.subprocess.run") as run:
                with self.assertRaisesRegex(RuntimeError, "sqry index not found"):
                    sqry.query("sqry", root, "kind:function", limit=10, timeout=30)
                run.assert_not_called()

    def test_query_passes_expression_as_one_argument(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".sqry").mkdir()
            with patch(
                "engineering_os.sqry.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0),
            ) as run:
                self.assertEqual(
                    sqry.query("sqry", root, "kind:method AND name:include_router", limit=5, timeout=20),
                    0,
                )
            command = run.call_args.args[0]
            self.assertEqual(command[command.index("--limit") + 1], "5")
            self.assertEqual(command[command.index("--timeout") + 1], "20")
            self.assertIn("kind:method AND name:include_router", command)
            self.assertEqual(command[-1], str(root))

    def test_index_does_not_modify_gitignore_unless_requested(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with patch(
                "engineering_os.sqry.subprocess.run",
                return_value=subprocess.CompletedProcess([], 0),
            ) as run:
                self.assertEqual(sqry.index("sqry", Path(directory), threads=4), 0)
            command = run.call_args.args[0]
            self.assertNotIn("--add-to-gitignore", command)
            self.assertIn("--threads", command)


class RepositoryConnectionTests(unittest.TestCase):
    def test_connect_creates_codex_and_opencode_project_configs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            created = connect_repository(root)
            self.assertEqual(len(created), 2)
            codex = (root / ".codex" / "config.toml").read_text(encoding="utf-8")
            self.assertIn('[mcp_servers.codebase_memory]', codex)
            self.assertIn(f'args = ["mcp", "--project", "{root.name}"]', codex)
            opencode = json.loads((root / ".opencode" / "opencode.json").read_text(encoding="utf-8"))
            self.assertEqual(opencode["mcp"]["codebase_memory"]["command"], ["open-engine", "mcp", "--project", root.name])
            self.assertFalse(opencode["mcp"]["codebase_memory"]["codemode"])
            self.assertEqual(connect_repository(root), [])

    def test_connect_upgrades_older_managed_server_settings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            codex_path = root / ".codex" / "config.toml"
            codex_path.parent.mkdir()
            codex_path.write_text(
                '[mcp_servers.codebase_memory]\ncommand = "engos"\nargs = ["mcp"]\nenabled = true\n',
                encoding="utf-8",
            )
            opencode_path = root / ".opencode" / "opencode.json"
            opencode_path.parent.mkdir()
            opencode_path.write_text(
                json.dumps({"mcp": {"codebase_memory": {"type": "local", "command": ["engos", "mcp"]}}}),
                encoding="utf-8",
            )

            connect_repository(root, "sample")

            codex = codex_path.read_text(encoding="utf-8")
            self.assertIn('command = "open-engine"', codex)
            self.assertIn('args = ["mcp", "--project", "sample"]', codex)
            opencode = json.loads(opencode_path.read_text(encoding="utf-8"))
            server = opencode["mcp"]["codebase_memory"]
            self.assertEqual(server["command"], ["open-engine", "mcp", "--project", "sample"])
            self.assertFalse(server["codemode"])

    def test_connect_merges_existing_codex_and_opencode_settings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            codex_path = root / ".codex" / "config.toml"
            codex_path.parent.mkdir()
            codex_path.write_text('model = "example"\n', encoding="utf-8")
            opencode_path = root / ".opencode" / "opencode.json"
            opencode_path.parent.mkdir()
            opencode_path.write_text(json.dumps({"theme": "dark", "mcp": {"existing": {"enabled": True}}}), encoding="utf-8")

            connect_repository(root)

            self.assertIn('model = "example"', codex_path.read_text(encoding="utf-8"))
            config = json.loads(opencode_path.read_text(encoding="utf-8"))
            self.assertEqual(config["theme"], "dark")
            self.assertIn("existing", config["mcp"])
            self.assertIn("codebase_memory", config["mcp"])

    def test_jsonc_conflict_does_not_partially_write_codex_config(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "opencode.jsonc").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "already exists"):
                connect_repository(root)
            self.assertFalse((root / ".codex" / "config.toml").exists())


if __name__ == "__main__":
    unittest.main()
