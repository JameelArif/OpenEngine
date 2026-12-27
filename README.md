# Engineering OS

Engineering OS is a local-first development intelligence platform. Its first milestone is a persistent, evidence-linked repository explorer. It should reduce the time and context cost of software work while escalating consequential tasks to stronger coding agents when evidence supports doing so.

The long-term system is designed to map each repository's applications, code, dependencies, APIs, data and event flows, tests, business behavior, and bug history. It combines lexical, structural, and local semantic retrieval, keeps claims tied to evidence and freshness, and recommends or routes each task to a capable local or hosted agent under user-controlled cost limits.

## Start here

- [Quick start: install, prepare a repository, and search](docs/QUICKSTART.md)
- [User guide: daily workflow and tool reference](docs/USER_GUIDE.md)
- [Product requirements](docs/PRD.md)
- [Architecture and Phase 0 evaluation](docs/ARCHITECTURE.md)
- [Execution plan](docs/EXECUTION_PLAN.md)

## First working slice

The preview supports local Git checkouts, content indexing, optional symbol indexing, local search, and a repository overview. Start with the [quick start](docs/QUICKSTART.md); it walks through setup and the dashboard. The command line also provides the same core actions for scripted use.

The dashboard binds to `127.0.0.1` and stays available while `engos serve` runs. It can register checkouts, build content and symbol indexes, search, and show the indexer's repository overview. Stop it with `Ctrl+C` in the terminal. `engos explore --open` starts Codebase Memory MCP's built-in CBM Lens at `http://127.0.0.1:9749`, where the indexed graph, source navigation, impact and coverage views live. Follow the [quick start](docs/QUICKSTART.md) for the user-facing workflow and current limits.

`engos structural` is a thin wrapper over sqry's local AST graph. It can index, report status, and run sqry's own query language. Indexes are stored in each checkout's `.sqry/` directory. Adding that path to the repository's `.gitignore` is opt-in through `engos structural index <repo> --add-to-gitignore`. A forced sqry build parses the repository again; it does not incrementally re-index only changed files.

The dashboard and CLI provide repository exploration and launch separate Codex or OpenCode coding sessions. Run `engos connect <repo>` after adding a checkout to give its Codex and OpenCode sessions project-scoped Codebase Memory tools. These tools provide searchable repository evidence on demand; they do not load the entire repository into every prompt. Automatic model routing is not connected.

The development workspace includes pinned Windows binaries for Codebase Memory MCP v0.13.0, sqry v33.0.1, and OpenCode v2.6.7 under `.tools/`; their archives and validation files are included too. Codebase Memory's release archive and executable match the published SHA-256 values. Large executable and archive files are stored with Git LFS. `engos connect <repo>` writes project-scoped Codex and OpenCode MCP settings that call the installed `engos mcp` server. Codex loads project config only for trusted projects, so trust a connected checkout and reopen the Codex session to activate it. On another machine, install Git LFS and Python 3.11+, clone this repository, then run `python -m pip install -e .`. Indexing and structural repository analysis run locally and do not require paid AI calls. Semantic retrieval uses the indexer's bundled code embeddings; it is separate from the optional local coding LLM. `repo remove` only removes the local registry entry; it does not delete source files or the index.

## Current evaluation setup

- sqry v33.0.1 is bundled under `.tools/sqry-v33.0.1/`. It is available through the Engineering OS CLI and dashboard; it is not currently exposed to coding agents as an MCP server. The release hashes match the upstream manifest; its GitHub attestation has not been verified because GitHub CLI is not authenticated.
- Agent Orchestrator's Codebase Memory connector is enabled for new AO sessions. AO's sqry connector failed MCP initialization and was removed. No agent task has been dispatched.
- The public ripgrep, FastAPI, and sparse Next.js fixture snapshots are included under `.tools/evaluation-fixtures/`. Their measured index coverage and limitations are in [the benchmark report](docs/benchmarks/repository-indexing-2026-12-27.md); the 21-case draft is in [the expected-evidence set](docs/benchmarks/repository-questions-v0.1.json).
- The local preview is running at `http://127.0.0.1:8765/`; CBM Lens is running at `http://127.0.0.1:9749/`. Both bind to localhost. Stop the preview by stopping the `python -m engineering_os.cli serve` process.
- This Windows account currently has the Codex CLI and OpenCode launchers, but neither provider is signed in. Ollama is not installed or running on this build workstation; local inference needs the intended GPU machine.

## Current setup facts

- Build workstation: Windows 10 Pro, Intel Core i5-6200U (2 cores / 4 threads), 15.4 GiB RAM, Intel HD Graphics 520. This is where the project is being developed, not the intended runtime hardware.
- Intended runtime system: powerful CPU, NVIDIA RTX 5070, 32 GiB DDR5 RAM. Exact CPU and GPU VRAM are not yet recorded.
- The current workspace was empty when this project was initialized and is not connected to a Git repository.
- The product is designed for multiple repositories. The user's large monorepo can be added later as an additional benchmark, but it is not needed to build the reusable core.
- Local indexing, retrieval, and inference are target capabilities. Benchmark model quality and throughput on the RTX 5070 system; use the current build workstation only for development and lightweight checks.

## Working principle

Reuse proven open-source components where they meet measured requirements. Keep durable business and engineering knowledge in an exportable format owned by this project. Do not add infrastructure or paid model calls without showing the quality or operational benefit.



