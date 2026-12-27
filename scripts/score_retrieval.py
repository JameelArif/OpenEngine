"""Score Codebase Memory BM25 and semantic retrieval against the draft fixture."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engineering_os.cli import indexer_executable


DATASET = ROOT / "docs" / "benchmarks" / "repository-questions-v0.1.json"
OUTPUT = ROOT / ".tools" / "evaluation-fixtures" / "retrieval-results-v0.1.json"
PROJECTS = {
    "ripgrep": "eval-ripgrep",
    "fastapi": "eval-fastapi",
    "nextjs": "eval-nextjs",
}


def _ranked_files(payload: dict[str, Any], mode: str) -> list[str]:
    result = payload.get("semantic", {}) if mode == "semantic" else payload
    if not isinstance(result, dict):
        return []
    cols, rows = result.get("cols", []), result.get("rows", [])
    if not isinstance(cols, list) or not isinstance(rows, list):
        return []

    files: list[str] = []
    for row in rows:
        if isinstance(row, list):
            item = dict(zip(cols, row))
        elif isinstance(row, dict):
            item = row
        else:
            continue
        path = item.get("file") or item.get("path")
        if path:
            normalized = str(path).replace("\\", "/").casefold()
            if normalized not in files:
                files.append(normalized)
    return files


def _run_query(binary: str, case: dict[str, Any], mode: str, limit: int) -> list[str]:
    project = PROJECTS[case["repository"]]
    command = [
        binary,
        "cli",
        "--quiet",
        "search_graph",
        "--project",
        project,
        "--limit",
        str(limit),
    ]
    if mode == "bm25":
        command.extend(["--query", case["question"]])
    else:
        terms = re.findall(r"[\w$.-]+", case["question"], flags=re.UNICODE)
        command.extend(["--semantic-query", json.dumps(terms, ensure_ascii=False)])
    command.extend(["--format", "json"])

    result = subprocess.run(
        command,
        check=False,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=90,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f"Indexer exited {result.returncode}.")
    try:
        return _ranked_files(json.loads(result.stdout), mode)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Indexer returned invalid JSON: {exc}") from exc


def _summarize(rows: list[dict[str, Any]], limit: int) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    for mode in ("bm25", "semantic"):
        selected = [row for row in rows if row["mode"] == mode]
        summary[mode] = {
            "questions": len(selected),
            "hit_at_5": sum(row["hit_at_5"] for row in selected) / len(selected),
            "hit_at_10": sum(row["hit_at_10"] for row in selected) / len(selected),
            "mean_expected_file_recall_at_10": sum(
                row["expected_file_recall_at_10"] for row in selected
            ) / len(selected),
            f"mean_reciprocal_rank_at_{limit}": sum(
                1 / row["first_expected_rank"] if row["first_expected_rank"] else 0
                for row in selected
            ) / len(selected),
            "by_repository": {},
        }
        for repository in PROJECTS:
            subset = [row for row in selected if row["repository"] == repository]
            if not subset:
                continue
            summary[mode]["by_repository"][repository] = {
                "questions": len(subset),
                "hit_at_5": sum(row["hit_at_5"] for row in subset) / len(subset),
                "hit_at_10": sum(row["hit_at_10"] for row in subset) / len(subset),
                "mean_expected_file_recall_at_10": sum(
                    row["expected_file_recall_at_10"] for row in subset
                ) / len(subset),
            }
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=50, help="retrieval window per query (default: 50)")
    parser.add_argument("--case-limit", type=int, help="run only the first N cases for a quick smoke check")
    args = parser.parse_args(argv)
    if args.limit < 10:
        parser.error("--limit must be at least 10 because this report measures hit@10")
    if args.case_limit is not None and args.case_limit < 1:
        parser.error("--case-limit must be positive")

    binary = indexer_executable()
    if not binary:
        parser.error("Codebase Memory MCP is unavailable; run `engos doctor` first")
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    cases = dataset["cases"]
    if args.case_limit:
        cases = cases[: args.case_limit]

    results: list[dict[str, Any]] = []
    started = time.perf_counter()
    for case_number, case in enumerate(cases, 1):
        for mode in ("bm25", "semantic"):
            ranked = _run_query(binary, case, mode, args.limit)
            expected = [
                evidence["path"].replace("\\", "/").casefold()
                for evidence in case["expected_evidence"]
            ]
            ranks = {path: rank for rank, path in enumerate(ranked, 1)}
            matched_ranks = {path: ranks[path] for path in expected if path in ranks}
            matched_at_10 = sum(rank <= 10 for rank in matched_ranks.values())
            first_rank = min(matched_ranks.values()) if matched_ranks else None
            results.append({
                "id": case["id"],
                "repository": case["repository"],
                "mode": mode,
                "expected_files": len(expected),
                "matched_files_at_limit": len(matched_ranks),
                "matched_files_at_10": matched_at_10,
                "hit_at_5": any(rank <= 5 for rank in matched_ranks.values()),
                "hit_at_10": matched_at_10 > 0,
                "expected_file_recall_at_10": matched_at_10 / len(expected),
                "first_expected_rank": first_rank,
                "expected_path_ranks": matched_ranks,
                "returned_unique_files": len(ranked),
            })
        if case_number % 5 == 0 or case_number == len(cases):
            print(f"completed {case_number}/{len(cases)} questions", flush=True)

    duration = round(time.perf_counter() - started, 2)
    output = {
        "dataset": DATASET.name,
        "retrieval_limit": args.limit,
        "summary": _summarize(results, args.limit),
        "cases": results,
        "duration_seconds": duration,
    }
    destination = OUTPUT
    if args.case_limit:
        destination = OUTPUT.with_name(f"retrieval-smoke-{args.case_limit}.json")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output["summary"], indent=2))
    print(f"duration_seconds={duration}")
    print(f"details={destination.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
