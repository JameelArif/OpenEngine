# Development Execution Plan

**Status:** Foundation prototype running; first three-repository index comparison recorded; Phase 0 evaluation incomplete; Milestone 1 is not accepted
**Date:** 2026-12-27

## Current snapshot

| Area | What is done | What is still unproven or missing |
|---|---|---|
| Local repo tools | Codebase Memory MCP v0.13.0 and CBM Lens are installed; three public fixtures are registered and indexed. The CLI wraps both CBM and sqry index/status/query; a 21-question draft has preliminary retrieval scores. | Expected paths are not independently reviewed; the user's target monorepo is not measured. Full freshness and recovery checks are also missing. |
| Agent workflow | OpenCode v2.6.7 and the Codex CLI launcher are installed. `engos work <repo>` / dashboard open OpenCode; `engos codex <repo>` / dashboard open Codex. `engos connect <repo>` now writes project-scoped Codebase Memory MCP settings for both. | Neither provider is currently signed in. The new project connection still needs a real target checkout and a live agent handshake. Ollama is not installed on this build workstation. Local-model quality, worktree/review/PR workflow, and the user's target monorepo remain unvalidated. |
| Structural search | sqry v33.0.1 is bundled under `.tools/`, its release checksum and four executable checksums match the published manifest, and it indexed the three fixtures. | sqry is not currently exposed to coding agents as MCP. GitHub attestation verification could not run because GitHub CLI is not authenticated. sqry has two observed Next.js parse failures and its graph must be checked against the actual monorepo before selection. |
| Vector storage | The user reports that a separate Rust sidecar uses SatoriDB. | No Rust sidecar, Cargo manifest or SatoriDB reference was found in the available local project checkouts. Its interface, persistence/recovery, and Linux/WSL2 path have not been inspected here. |
| Models and cost | OpenCode can connect hosted providers and discover Ollama models; Engineering OS reports launcher/service availability and gives setup steps. | OpenCode and Codex are not signed in here. No Ollama service or local model is available here. Model capability records, budget enforcement and automatic/recommended routing have not been implemented or measured. The RTX 5070 target has not been benchmarked. |
| Deep project knowledge | Requirements cover code structure, applications, flows, business rules, bugs, docs and source-backed evidence. | Business-flow and bug coverage has not been tested against a real target repository or its docs/issues/logs. The product must report coverage and uncertainty; it cannot promise perfect knowledge of every dynamic behavior. |

**Overall:** the foundation is usable for integration experiments, not yet the finished development environment. Phase 0 and Milestone 1 acceptance remain open.

## Remaining work in order

1. Finish the repeatable evaluation fixture: the three repositories, pinned commits and a 21-question expected-evidence draft are recorded under `docs/benchmarks/`. Manually review and score those cases, tighten expected source spans, then add questions only if coverage is missing.
2. Continue the sqry/Codebase Memory/ripgrep comparison using that fixed query set. Preliminary CBM retrieval scoring exists, but expected paths need independent review; sqry has only separate structural probes so far. Given the measured semantic retrieval gap, assess ham-zax Satori against the same cases only after checking its AGPL-3.0-only terms and WSL2 runtime fit. This machine has only Docker Desktop registered in WSL, not a general Linux distro. Incremental correctness and full resource parity are untested. Inspect the separate Rust sidecar before deciding how SatoriDB belongs in the Windows/WSL2 runtime.
3. Choose and document the repository-intelligence composition from measured results. Complete Milestone 1 coverage, lifecycle, provenance, stale-data handling, retrieval and uncertainty behavior; do not call it accepted until the PRD criteria have evidence.
4. Exercise one representative change through Agent Orchestrator using the chosen repo tools after a provider and task are selected. Verify the plan, evidence, isolated worktree, code diff and review/verification path. PR creation/pushing is not currently validated.
5. Complete OpenCode's ChatGPT/Codex provider authorization; connect Ollama on the RTX 5070/32 GB system and record its model/tool-use capabilities. Then build Recommend/Manual modes and an Auto policy with budget limits, escalation rules and logged reasons. Do not enable Auto before replay-based evaluation.
6. Add durable business/bug memory and cross-application flow views from source, tests, docs and approved issue/PR/log evidence. Track provenance, confidence, commit and freshness.
7. Select the daily UI and finish recovery, observability, setup and acceptance reviews across multiple repositories. Keep the dashboard only if it fills a measured gap in the selected upstream workflow.

The product goal stays the same through these steps: one coherent workflow for unrelated and complex repositories, with source-backed understanding and a reasoned choice among local, free and paid agents. Cost controls must not force hard tasks onto models that have not demonstrated the ability to handle them.

## Phase 0 — research and technical validation

### 0.1 Establish inputs

- Assemble a public or sanitized multi-repository evaluation suite; include the user's monorepo later if available, but do not block product development on access to it.
- Record repository size, language/framework inventory, package boundaries, generated/vendor exclusions, Git workflow and privacy constraints for each evaluation case.
- Collect 20–40 real questions that matter to the developer, including cross-app flows and change impact.
- Record provider subscriptions, usage limits, and hard spend limits before designing hosted routing. Treat subscription entitlement and API billing as separate execution paths.
- Capture the preferred editor/workflow traits from Cursor and identify one simple primary interface; do not make the user operate several experimental UIs.

**Done when:** evaluation inputs are documented and can be repeated against a named commit.

### 0.2 Build a candidate comparison fixture

- Pin candidate release/commit and record license, supported languages, install method, persistent data location and documented limitations.
- Evaluate pinned sqry v33.0.1 and Codebase Memory MCP on the same checkout for structure, exact evidence, language coverage, freshness, indexing cost and query quality. Compare SatoriDB only with real vector-backend requirements from its Rust sidecar; compare ham-zax Satori only if natural-language retrieval remains a measured gap. Compare Serena and relevant SCIP indexers for language-specific structural coverage.
- Compare ripgrep as exact-search baseline; add Zoekt only if needed for corpus-scale search.
- Check current Windows support and failure/recovery behavior.

**Done when:** the comparison matrix has evidence, not only feature claims, and a clear recommendation for each Milestone 1 capability.

### 0.3 Benchmark quality and operating cost

- Score evidence retrieval and answer support against manually reviewed expected files/spans.
- Measure cold/incremental indexing time, peak memory, disk use and query latency.
- Verify citation locations against the indexed commit and mutate a fixture file to test invalidation.
- Test offline indexing and ensure the candidate makes no hosted AI calls.

**Done when:** a reproducible benchmark report identifies the baseline, limitations and acceptance thresholds.

### 0.4 Finalize technical choices

- Select the base indexer and its integration boundary.
- Compare the existing CBM Lens repository UI with Agent Orchestrator's desktop workflow and select one primary daily interface. Check repository navigation, evidence access, provider setup, multi-repo handling, worktrees, reviews and PR flow.
- Compare the existing CLI with commands exposed by the selected tools. Keep only glue that makes an essential cross-tool workflow measurably easier or more reliable.
- Decide whether a product-owned API/UI is needed now or whether an MCP integration is enough to prove Milestone 1.
- Do not expand the dashboard before this decision.
- Decide storage based on measured durability/query needs; avoid starting PostgreSQL/Docker by default.
- Record dependencies, licenses, data ownership, upgrade plan and rejected alternatives.

**Done when:** architecture decisions and rationale are updated in `docs/ARCHITECTURE.md`.

**Reuse gate:** for every proposed custom component, record the user need, the best existing project that nearly covers it, the exact gap, and the measured reason reuse/configuration is insufficient. If no concrete gap exists, do not build the component.

## Milestone 1 — Repository Intelligence Engine

### Current implementation status

- Implemented the first local CLI slice: prerequisite discovery, multi-repository Git checkout registration, registry listing/removal, delegated index/status commands, BM25/semantic search, architecture overview, and symbol call tracing through Codebase Memory MCP.
- Added a direct sqry adapter with repo-scoped index, status and bounded structural query commands. It checks for an existing index before querying, exposes a full rebuild explicitly, and leaves `.gitignore` unchanged unless the user passes `--add-to-gitignore`. The adapter resolves `ENGOS_SQRY_BIN`, the workspace pin or PATH.
- Added seven standard-library unit tests for result caps, positive limits, query timeouts, sqry index checks and argument safety. Direct sqry CLI and MCP queries both returned the expected FastAPI `include_router` definitions. sqry's `sqry_query` planner grammar differs from its core `hierarchical_search`/CLI grammar; this is recorded in the benchmark report.
- The registry is user-local and contains checkout paths plus registration timestamps. Removing an entry does not delete source files or an upstream index.
- A workspace-local Codebase Memory MCP v0.13.0 Windows executable and its release files are bundled under `.tools/`. The release archive checksum and executable checksum match the published release values.
- First end-to-end indexing of this workspace completed in 10.9 seconds: 14 files, 154 graph nodes, 343 edges, zero parser-partial/skipped files, and three unresolved calls. BM25 lookup for `register_repository` returned its definition in `engineering_os/cli.py`; the architecture query identified Python, TOML, and HTML. This validates plumbing on a small mixed-format project, not quality on large or unfamiliar repositories.
- The dashboard is an exploratory preview. A user-directed usability pass added a guided repository flow, plain-language search choices, separate content/symbol index actions, and a quick-start guide. It overlaps with CBM Lens and is not yet selected as the product UI; agent execution and model routing remain unimplemented. The CLI is integration glue under evaluation, not a commitment to maintain a parallel code-indexing tool.
- OpenCode v2.6.7 is installed from its official Windows binary. Global OpenCode config connects Codebase Memory and sqry; global instructions require source-backed work and focused context. Global Codex MCP config connects both tools. `engos work` and the dashboard launch action open registered repositories in OpenCode. ChatGPT/Codex provider sign-in is pending browser authorization, and no Ollama runtime/model exists on this workstation.
- Codebase Memory MCP's built-in CBM Lens is now running at `http://127.0.0.1:9749`; its live project list includes this checkout. It provides source/graph exploration, architecture, impact and coverage views. The Engineering OS dashboard runs at `http://127.0.0.1:8765` and links to Lens. `engos explore --open` is thin launch glue for the upstream UI.
- The current workspace includes a project-scoped Codebase Memory MCP entry. `engos connect <repo>` writes a matching project-scoped MCP entry for other checkouts in both Codex and OpenCode. Codex must trust each checkout before loading that project config. sqry MCP tool discovery and direct query calls over stdio have been probed separately, but sqry is not included in the new agent connection. No live tool handshake has been completed in a connected coding session.
- Agent Orchestrator v0.16.2 is installed per user; its local daemon is healthy and the `smart` project is registered on branch `main`. Setup detected the active Codex sign-in. No GitHub login or remote is present, and no agent task has been dispatched.
- AO's `codebase-memory` connector is enabled and its connector test connects to the pinned local MCP server, listing all 17 tools. It applies to new AO sessions in every registered project except `smart`; that exclusion avoids loading a second copy alongside this workspace's Codex project config. This validates connector transport/tool discovery, not end-to-end agent use or code quality.
- sqry v33.0.1 indexed three fixtures: ripgrep 108 source files / 44,123 nodes / 55,334 canonical edges in 7.72s; FastAPI 1,263 / 85,292 / 85,862 in 23.43s; sparse Next.js 2,457 / 255,802 / 208,599 in 82.99s. Peak working set was sampled at 154.9 MiB for FastAPI and 429.1 MiB for Next.js; the ripgrep sampling missed its short-lived process. Codebase Memory indexed broader file sets in 29.4s, 72.8s and 120.2s respectively, with 5,038/25,307, 34,687/92,843 and 77,663/469,490 nodes/edges. These runs are not apples-to-apples because the tools include different files and relation types. See the benchmark note for query outcomes and parser caveats.
- The user clarified that SatoriDB is used by a separate Rust sidecar. It is a separate MIT-licensed embedded vector store, latest release v0.1.2, Linux-only with `io_uring`; it is not a replacement for sqry or a complete semantic-retrieval layer. No sidecar files are present here, so its actual API and Windows/WSL2 runtime fit cannot yet be verified.
- A search of the available local project roots found no Cargo manifest or SatoriDB reference, so the sidecar cannot be inspected from the current machine state. Ollama is not available on this build workstation; the intended GPU system remains the place to validate local inference. OpenCode was subsequently installed and its Codebase Memory and sqry MCP connections were confirmed.
- On the 21-question draft, CBM BM25 found at least one expected file in the top 10 distinct files for 14/21 cases (66.7%); semantic search did so for 3/21 (14.3%). Mean expected-file recall@10 was 50.0% and 9.5%, respectively. The expected paths are not independently reviewed, and no answer generation/citation was scored. See the report for definitions and per-repository results. Semantic search remains experimental on these fixtures.
- On FastAPI, sqry's exact structural query found both `include_router` definitions and a bounded caller query returned five of 136 callers. On Next.js, a bounded name query included the expected `BaseServer.handleRequest` locations among 15 matches. These are separate structural probes, not a head-to-head score against BM25/semantic retrieval.
- A Codebase Memory semantic result could exceed Engineering OS's requested `--limit`; `engineering_os search --semantic --limit N` now truncates the returned JSON rows and reports the cap. This limits downstream output/token payload, not the indexer's retrieval work. The current result-cap behavior was checked with a five-result query.
- AO's `sqry` connector test returned `EOF during initialize`, so that failed entry was removed. Direct stdio MCP probing succeeded, and Codex's global config lists sqry. AO's Codebase Memory connector remains enabled and its 17-tool discovery test succeeds.
- Fixture and metric details are in `docs/benchmarks/repository-indexing-2026-12-27.md`. Public fixture snapshots are bundled under `.tools/evaluation-fixtures/`; the Next.js snapshot is intentionally sparse.
- The unrelated `ham-zax/satori` code-search project remains an optional candidate only if the paired sqry/CBM evaluation shows a natural-language retrieval gap. Its published CBM comparison uses CBM 0.11 and an older Satori build; its documented Windows path is WSL2, and it is AGPL-3.0-only.
- Lens and the dashboard both passed a local HTTP availability check. This validates launch and integration plumbing; it is not a large-repository quality benchmark or a full UI comparison.
- Next: independently review and refine the 21-question draft, score sqry structural queries against its expected spans, rerun both retrieval systems, and verify index invalidation/recovery. Finish OpenCode's provider sign-in, launch a real task only after the target repository is registered, inspect the actual SatoriDB sidecar if it becomes available locally, and benchmark local models on the RTX 5070 target. Keep automatic model routing disabled until these tests support it.

### 1.1 Repository lifecycle

Implement/configure add, inspect, index, refresh, status and remove for a local checkout. Capture commit identity and exclude configured generated, vendored, secret and oversized files. Make indexing resumable and safe to retry.

### 1.2 Evidence-backed retrieval

Provide exact text/symbol search and structural graph queries first. Add local semantic retrieval only if benchmarked value exceeds its compute and maintenance cost. Return repository-relative path, line span, commit and evidence excerpt.

### 1.3 Durable, freshness-aware knowledge

Persist index metadata across restart. Store verified notes separately from derived records. On changes, update affected source records and mark claims stale when dependencies/evidence change. Make full rebuild and export available.

### 1.4 Question answering boundary

Start with evidence retrieval and a compact answer contract. If an LLM is used, it receives only selected evidence and must cite it. Permit no-evidence answers to say so. Keep local/non-LLM search operational without a model.

### 1.5 Evaluation and acceptance review

Run the fixed query set and capture evidence quality, citation correctness, uncertainty behavior, index resources and incremental behavior. Review false positives and false negatives manually, revise the fixture, and report measured results before declaring acceptance.

### 1.6 Repository coverage and knowledge map

Expose per-repository coverage for indexed paths, languages, structure/relationship types, embedding availability, skipped areas and freshness. Add source-backed views for applications/services, APIs/data/events, user/business workflows, tests and known bug evidence as those inputs become available. Do not infer business behavior from symbol proximity alone; label hypotheses and let the user confirm or correct them.

## Later phases (not implementation commitments yet)

- **Phase 2:** temporal business memory and knowledge correction workflow. Ingest user-approved docs, issue/PR evidence, tests and optional runtime traces. Evaluate whether a temporal graph earns its operational/model cost.
- **Phase 3:** a provider/agent capability registry and adapters for local runtimes (Ollama, LM Studio, vLLM), hosted APIs and installed agents (Codex, Claude Code, Copilot, OpenCode and future compatible providers). Deliver Recommend, Auto and Manual modes in one supported workflow.
- **Phase 4:** replay-based model/agent selection based on task outcomes and total cost per success. Compare a conservative product-owned policy with RouteLLM and vLLM Semantic Router only if those candidates fit the actual agent interfaces. Route complex or uncertain tasks to proven strong agents; use local models only for validated task classes. Give the user a reasoned recommendation before dispatch.
- **Phase 5:** isolated worktree execution, verification, recovery and PR preparation.
- **Phase 6:** UI and cost/quality dashboard based on workflows proven valuable in use.

## Risks and mitigations

| Risk | Response |
|---|---|
| Target repository has unsupported or weakly indexed languages | Inventory language mix first; test language-server/SCIP options and keep exact search fallback. |
| Attractive project demos do not match target-repo quality | Benchmark on the same checkout and query set before adopting. |
| Index-derived relationships are mistaken for business truth | Label observed/inferred evidence and maintain claim freshness/verification state. |
| Local model is incorrectly selected for a difficult task | Evaluate by task class on the RTX 5070 target system; make low-confidence and high-impact cases escalate to a strong agent. |
| Multiple frameworks duplicate orchestration/storage and increase maintenance | Add each only after documenting a gap and measured benefit. |
| Upstream changes or licenses block integration/distribution | Pin versions, monitor releases, preserve adapter boundaries and review dependency licenses. |
| Hosted model use leaks source or exceeds budget | Explicit provider configuration, least-privilege prompts, cost records and hard budget gates. |

## Current blockers to repository-specific validation

The current Git workspace is the Engineering OS project, not the user's application monorepo. A repo-agnostic implementation can proceed using a multi-repository public/sanitized evaluation suite. Access to the user's application repositories will be needed later to measure personalized fit, but is not a blocker for Phase 0 or the initial product architecture.
