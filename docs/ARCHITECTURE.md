# Technical Architecture and Phase 0 Evaluation

**Status:** Proposed; integration choices are hypotheses until benchmarked on the target monorepo.  
**Date:** 2026-12-27

## 1. Architecture principles

- Local-first and useful without an LLM.
- Evidence before generated explanation: source locations and deterministic relationships are the backbone.
- Reuse adapters and components; avoid maintaining a fork unless a required capability cannot be integrated upstream.
- Persist canonical user-verified knowledge independently of rebuildable indexes.
- Start with one storage system and add services only after a benchmark shows a need.
- Every model route and derived claim is observable and explainable.

## 2. Proposed logical components

1. **Repository connector:** local Git checkout first; captures commit, branches and file changes. Support multiple repositories with isolated settings/indexes. GitHub clone/import can follow without requiring a hosted app; keep the connector boundary open to other Git hosts.
2. **Indexer:** file filtering, manifest/framework discovery, parsers/indexers, symbol and dependency facts, source maps, incremental invalidation.
3. **Knowledge store:** repository/commit metadata, entities/edges, provenance, verified notes and freshness. Start with the storage offered by the best-fitting index component; assess PostgreSQL + pgvector only if it solves a demonstrated multi-user, query, backup or scale requirement.
4. **Retrieval:** ripgrep for exact local search, structural graph/symbol queries from the index, then optional hybrid retrieval combining text and local embeddings. Ranking must retain provenance.
5. **Answer layer:** composes evidence into an answer through a local or authorized hosted model. It must abstain when retrieval is inadequate and return citations.
6. **Workflow/model adapters:** later layer for OpenCode, Codex, Claude Code, Ollama and additional agents/models. Support common API protocols plus native adapters where subscription-based CLI access requires them. Repository intelligence stays independent of a specific provider or agent UI.
7. **Evaluation and telemetry:** fixed repository questions, expected evidence, scoring, resource metrics, provider cost and outcome records.
8. **Task/agent router (later phase):** a conservative policy layer informed by the repository index, impact signals and measured agent outcomes. Cheap deterministic checks handle clear decisions; paid model judgment is used only when the expected quality gain justifies its cost.
9. **Capability registry:** normalized descriptions of connected agent/model capabilities, context limits, available tools, protocol/auth method, privacy boundary, price/plan usage where available, and measured outcomes. Keep provider-specific details in adapters.

## 3. Phase 0 shortlist and initial disposition

| Project | What primary sources establish | Initial disposition / question to validate |
|---|---|---|
| [Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator) | Apache-2.0 local desktop/CLI workflow, isolated worktrees, and adapters for many installed coding agents; upstream documents Windows downloads. | Strong candidate for later workflow/UI reuse. It is not the repository knowledge store or our quality router. Test Windows fit, adapter control and integration boundaries before adopting it as the product shell. |
| [Codebase Memory MCP](https://github.com/DeusData/codebase-memory-mcp) | MIT-licensed local persistent code/document/config/infrastructure graph, MCP access and search/impact tools; core indexing/querying is described as not needing hosted APIs. Upstream documents a Windows PowerShell install. | First candidate to benchmark for Milestone 1. Validate language coverage, install reliability, incremental correctness, evidence/freshness behavior and query quality on the actual repo. Its README currently calls out a Defender false-positive report for some releases; verify the exact release checksums/signatures and assess this on our machine. Preserve product-owned verified memory independently. |
| [sqry v33.0.1](https://github.com/verivus-oss/sqry/tree/v33.0.1) | MIT-licensed, local AST-backed symbol/relationship graph with CLI, MCP, daemon and LSP; release supports native Windows x64. Its pinned README reports 37 language plugins, 28 with full relation support and 39 standalone MCP tools. Its “semantic” search is code-structure-based, not embedding retrieval. | User-identified pinned baseline and strongest direct candidate for structural code intelligence. Measure exact language/plugin coverage, call-resolution accuracy, full-rebuild cost, stale-index behavior and large-monorepo query quality. Compare with Codebase Memory instead of assuming both indexes are needed. |
| [SatoriDB](https://github.com/nubskr/satoriDB) | MIT-licensed embedded Rust approximate-nearest-neighbor vector database with disk-backed storage. It is a storage/query engine, not a code parser, embedding model, hybrid search system or agent MCP server. | The user reports an existing Rust sidecar uses it. Evaluate that integration's persistence, recovery, latency and Windows/WSL2 deployment path. Upstream's latest release is v0.1.2 and it documents Linux-only `io_uring`, so platform fit and API stability are material risks. Its billion-vector benchmark needs roughly 1 TB of dataset downloads; that is benchmark data, not a runtime requirement, and does not establish code-repository performance. |
| [Satori code search (ham-zax, separate project)](https://github.com/ham-zax/satori) | Current upstream describes local semantic + BM25 + exact retrieval, local reranking, MCP source navigation and native local storage. Its current install docs require Node.js 22.22+ on Linux, including WSL2, and the repository declares AGPL-3.0-only. | The CBM semantic gap makes this a relevant comparison candidate. Existing comparisons are not a same-version run on this 21-case set. This workstation has Node 24 but no general WSL distro and its Docker daemon is stopped; check platform and license fit before investing in a run or packaging. |
| [Serena](https://github.com/oraios/serena) | Language-aware MCP navigation and editing built around language-server capabilities; the repository documents its project licensing. | Compare symbol resolution/edit tools with Codebase Memory and language-specific SCIP. Do not assume one replaces the other. Review GPL obligations before embedding/distributing the application; an external process integration may have different implications, obtain legal review if distribution is planned. |
| [SCIP](https://github.com/scip-code/scip) | An open code-intelligence index format with ecosystem-specific indexers. | Treat as an interoperability/precision layer for languages where a maintained indexer exists, not a universal monorepo solution. Inventory target languages and indexer freshness first. |
| [Graphiti](https://github.com/getzep/graphiti) | Temporal knowledge graph framework with incremental ingestion, provenance-oriented facts and hybrid retrieval. | Defer until Milestone 1 demonstrates a need for temporal business memory that simple versioned records cannot meet. Measure operational stack and extraction/model costs. |
| [vLLM Semantic Router](https://github.com/vllm-project/semantic-router) | Programmable model/compute decision layer with routing policies and an evaluation recipe workflow. | Candidate for a later routing benchmark. It routes model requests; it does not provide the coding-agent loop or repository impact understanding. Assess deployment weight on the RTX 5070 target system and fit to agent APIs. |
| [RouteLLM](https://github.com/lm-sys/RouteLLM) | Apache-2.0 framework to serve/evaluate routers, with trained router approaches and benchmark claims in its README. | Use as a baseline in a replay evaluation, not as a production decision by default. Published chat benchmarks do not establish coding-task success or total cost on our tasks. |
| [LangGraph](https://github.com/langchain-ai/langgraph) | Stateful workflows with persistence/checkpointing, durable execution and memory abstractions. | Adopt only when actual multi-step workflow/recovery needs justify its runtime. It may be redundant with an external orchestrator for the initial milestone. |
| [OpenCode](https://github.com/anomalyco/opencode) and [Ollama](https://github.com/ollama/ollama) | OpenCode is a coding agent; Ollama documents local model and agent integrations including OpenCode. | Optional local execution path after hardware/model/tool-call benchmarks. Local inference has no per-token provider bill, but has latency, electricity and capability costs. The intended RTX 5070 system makes local inference a serious candidate; measure model capability, VRAM use, latency and tool reliability before making it a default. |
| [ripgrep](https://github.com/BurntSushi/ripgrep) | Fast recursive exact text search. | Include as a low-cost baseline/fallback for exact search. |
| [Zoekt](https://github.com/sourcegraph/zoekt) | Trigram-based source code search with indexing and API/UI modes. | Consider only if the repository corpus or search needs outgrow ripgrep and the structural index. |
| [PostgreSQL](https://www.postgresql.org/docs/current/textsearch.html) + [pgvector](https://github.com/pgvector/pgvector) | PostgreSQL full-text search plus vector similarity can support hybrid search in one datastore. | Sound option if relational durability and shared querying are needed. Benchmark deployment/maintenance on Windows before adding Docker/Postgres; local single-user indexing may be simpler with the selected component's built-in store. |
| [Langfuse](https://github.com/langfuse/langfuse) / OpenTelemetry | Candidate telemetry and trace standards. | Defer. Start with local structured event records and OpenTelemetry-compatible boundaries; add Langfuse if it adds useful analysis without disproportionate infrastructure. |

**Licensing note:** license names and repository statements are screening inputs, not legal conclusions. Recheck the exact dependency/version and transitive licenses before redistribution. Serena's repository distinguishes licenses for components; treat the application as GPL-licensed unless counsel or the project clarifies the intended integration.

## 4. Preferred initial decisions

- Build Engineering OS as a product-owned integration layer around evaluated components rather than forking or replacing capable projects. Size the full stack to the user's requirements; do not impose a component-count target.
- **Shortlist, not a locked stack:** Agent Orchestrator for desktop sessions/worktrees/PR workflow; sqry v33.0.1 and Codebase Memory MCP/CBM Lens as structural repository-intelligence candidates; the existing SatoriDB sidecar as the vector-storage candidate to review; ham-zax Satori only if semantic retrieval is a measured gap; OpenCode as an agent/model adapter; Ollama for local inference; native Codex, Claude Code, and Copilot adapters where compatible. Validate which pieces compose cleanly on the target Windows setup and whether one UI can cover the daily workflow. Agent Orchestrator and repository explorers overlap in parts of their UX, so do not build or maintain another UI until a concrete unmet requirement is documented.
- **Current preview status:** the Engineering OS dashboard and CLI are prototypes for integration exploration, not an architectural commitment. CBM Lens already documents repository registration, indexing, source search, architecture views, and local code exploration. Agent Orchestrator already documents a desktop workspace with agent sessions, worktrees, reviews, and PR flow. Compare their actual workflows before expanding our dashboard. Retain custom UI/CLI only where it adds a measured cross-tool capability neither project provides.
- **Working composition to validate:** use Agent Orchestrator for coding/worktree/PR workflow; compare the user's pinned sqry v33.0.1 against the already-running Codebase Memory MCP on the same repo tasks, then choose one or keep both only if each covers a distinct measured gap. Evaluate SatoriDB within the actual Rust sidecar boundary, including its Linux requirement. OpenCode can provide local Ollama and supported subscription/model paths through its harness. This is a candidate composition, not a requirement to run all components if one already covers a need.
- Cover every required workflow, even when that takes several components. Give each component a clear responsibility and add integrations when they close a real coverage gap or improve quality, cost, setup, or reliability enough to justify their maintenance.
- Start with a simple, visible routing policy: user-selected strong agent for complex work; local model only for low-risk task classes demonstrated to work; no paid classifier call on every prompt. Measure outcomes before enabling automatic dispatch.
- Do not purchase another subscription until we check which existing provider entitlements can be used through these integrations and measure the real usage limits. Plan access and API billing are separate paths; actual available limits must be verified in the account and current provider terms.
- Compare pinned sqry and Codebase Memory MCP against ripgrep on the same repositories and tasks. Keep Serena and SCIP as candidates for languages where the leading structural indexer has a measured symbol-resolution gap. Do not run two full indexes by default unless the measured quality gain justifies their extra disk, memory, CPU and maintenance.
- Do not install Graphiti, LangGraph, a vector service, or a model router for Milestone 1 unless the benchmark demonstrates a specific gap.
- Keep PostgreSQL + pgvector as a candidate, not a commitment. Prefer one persistent store.
- Separate repository-derived facts from human-verified business knowledge. Store provenance, commit, observed time, confidence/verification status and freshness.
- Model each repository knowledge record with evidence and coverage: symbols/relations, semantic chunks/embedding version, workflow and business claims, bug evidence, and snapshot/freshness metadata. Every claim must be traceable to a source location, commit, test, issue/PR, supplied log, or user confirmation.
- Expose three routing modes: Recommend, Auto under a budget/policy, and Manual. A user can add providers through native agent adapters or standard API protocols; the capability catalog must distinguish an installed provider from a verified working connection.
- Use local embeddings only if target hardware can generate them within measured resource budgets. Exact and structural retrieval must still work without embeddings.
- Benchmark local coding models on the intended RTX 5070 system, recording exact CPU, VRAM, context size, tool-use reliability and task success. The current Windows build workstation is not the inference benchmark target.
- Prefer a compact, supported setup with one primary Cursor-like workflow. Keep local Ollama/OpenCode and hosted Codex/Claude Code behind adapters, with manual override and visible routing reasons.
- Use local models only for repository-specific task classes where measured results show that they work reliably. Send uncertain, cross-application and high-impact changes to a strong hosted agent, subject to configured budget and privacy rules.
- Do not add a model-based router that charges for every classification unless an offline replay benchmark shows its savings and quality gains exceed its own cost.

## 4.1 First live reuse comparison (2026-12-27)

- The pinned Codebase Memory MCP v0.13.0 daemon starts CBM Lens on `127.0.0.1:9749`; its project API lists the indexed Engineering OS checkout. The UI endpoint returned HTTP 200. This verifies the local binary, shared index, and Lens launch path.
- The Engineering OS dashboard at `127.0.0.1:8765` provides registry/index controls and now links to Lens. This is initial evidence that the custom surface can stay thin while the upstream tool owns deeper graph exploration. Both are still prototypes; this does not establish quality on the user's application monorepo.
- Agent Orchestrator v0.16.2 is installed per user, its Windows desktop process is running, its local daemon reports healthy, and it registered this checkout as `smart`. Setup detected Codex as authorized. It reports no GitHub login and no remote for this local repository; neither was added.
- AO's `codebase-memory` connector is enabled. Its connector test opened the local stdio MCP server and listed all 17 available tools. New AO sessions in other registered repositories receive this connector; `smart` is excluded to avoid a duplicate beside the project-scoped Codex MCP entry.
- The user clarified that sqry v33.0.1 is the intended pinned structural indexer and that a separate Rust sidecar uses SatoriDB. sqry is bundled under `.tools/`, its release archive and four executable SHA-256 values match the release manifest, and its CLI queries and direct MCP tool discovery were probed. sqry is not currently connected to coding agents through Engineering OS. GitHub attestation verification is still pending because GitHub CLI is not authenticated. No Rust sidecar files are present here; evaluate its actual repository and Windows/WSL2 runtime path before adding a connector.
- sqry and Codebase Memory were indexed against public ripgrep, FastAPI and sparse Next.js snapshots. The corpus sizes differ: sqry records source structures, while CBM also includes a broader set of docs/tests/configuration. sqry took 7.72s, 23.43s and 82.99s; CBM took 29.4s, 72.8s and 120.2s. On the draft 21-question set, CBM BM25 found at least one expected file in the top 10 distinct files for 14/21 questions (66.7%); CBM semantic retrieval did so for 3/21 (14.3%). Expected-file recall@10 was 50.0% versus 9.5%. These are preliminary retrieval-only scores against paths that still need independent human review. sqry's FastAPI `include_router` and Next.js `BaseServer.handleRequest` probes remain separate structural checks, not a same-query benchmark. Full definitions and caveats are in `docs/benchmarks/repository-indexing-2026-12-27.md`.
- On the sparse Next.js fixture, sqry logged two parser failures (one recursion-limit issue and one missing module name) and a slow `app-render.tsx` build warning. Its status also reported 4,351 import nodes without an enclosing scope. CBM reported 16 partially parsed files and 1,504 unresolved calls on that snapshot. Treat both graphs as partial evidence and keep uncertainty/coverage visible.
- The low CBM semantic score justifies evaluating ham-zax Satori as a separate semantic-search candidate. Current upstream requires Node.js 22.22+ on Linux (including WSL2), uses native local storage, and is AGPL-3.0-only. This machine has Node 24 but only Docker Desktop registered in WSL, and the Docker daemon is stopped. Keep the comparison pending until a suitable Linux runtime is available; do not treat SatoriDB as the same project.
- An `sqry` connector test in Agent Orchestrator failed with `EOF during initialize`; the failed entry was removed. Its Codebase Memory connector still discovers all 17 tools. A direct sqry MCP query works, but a live Codex agent handshake has not been tested. The MCP planner query grammar is distinct from the CLI/core grammar; use `sqry_query` without core-only predicates such as `lang:` or use `hierarchical_search` for the core grammar.
- The unrelated `ham-zax/satori` code-search project remains optional if the paired sqry/CBM evaluation shows a natural-language retrieval gap. Its published CBM comparison uses CBM 0.11 and an older Satori build; its documented Windows path is WSL2, and it is AGPL-3.0-only. See its [benchmark methods and limits](https://github.com/ham-zax/satori/blob/master/docs/BENCHMARKS.md).
- Provisional composition: Agent Orchestrator for task/worktree/PR management; keep sqry v33.0.1 and Codebase Memory MCP paired only through the fixed retrieval benchmark until their distinct value is clear. Keep Engineering OS code at the integration boundary. Evaluate SatoriDB in the Rust sidecar's own repository and process model. Remaining proof: score 20–40 representative questions, verify stale-index/incremental behavior and recovery, then run an isolated AO task and inspect the worktree/review flow.
- No model-provider credentials or subscriptions were changed. Machine-level settings include AO's user-local Codebase Memory connector and a global Codex sqry MCP entry. The project's Codebase Memory MCP entry remains project-scoped and trust-gated. Existing model credentials and sign-ins remain outside project-owned configuration.

## 5. Data model (logical, implementation-neutral)

- `Repository`: canonical local path/remote identity and configuration.
- `Snapshot`: commit id, indexed time, tool versions and index status.
- `SourceDocument`: path, content hash, language, line map and ignore state.
- `Symbol`: qualified name, kind and source span.
- `Relation`: typed edge (imports, calls, defines, configures, tests, routes-to, etc.) with evidence span and `observed | inferred` status.
- `KnowledgeClaim`: statement, evidence references, source snapshot, author/source, confidence, verification status, created/superseded times and `current | stale | disputed` state.
- `SemanticRecord`: repository-relative source span/chunk, content hash, embedding provider/model/version, vector, and source snapshot. Re-embedding is versioned and cannot silently overwrite the evidence location.
- `WorkflowClaim`: named user/business flow and ordered or conditional steps, with evidence links, cross-service relationships and uncertainty markers.
- `BugEvidence`: issue/PR/commit/test/log reference, observed symptom, affected symbols/files, resolution state and source timestamp.
- `AgentCapability`: provider/agent ID, auth path, protocol, tool support, context limit, data boundary, cost/plan metadata when available, benchmark profile and recent health state.
- `EvaluationCase`: query, expected evidence/answer properties, run configuration and score.

Indexes are rebuildable. User-verified claims and corrections are exportable and are not erased by a re-index.

## 6. Security and privacy boundaries

- Scan only configured repository roots and respect ignore/exclusion rules. Never execute repository scripts just to index.
- Treat source, docs and model outputs as untrusted input. Secrets must not be copied into prompts or logs.
- Local mode performs no external model request. Hosted providers require explicit configuration and show what data leaves the machine.
- Store credentials in the operating system credential store or provider tool; never in project config or logs.
- Record component versions/checksums and keep third-party processes least-privileged.

## 7. Evaluation method

Create a multi-repository evaluation suite with varied languages, frameworks, project sizes and monorepo/multi-app structures. Curate queries in four groups: repository map, symbol/reference lookup, cross-app flow, and change-impact/test discovery. For each query, record expected relevant files/spans and a human-scored answer rubric. Compare candidate systems on the same checkout/commit and machine. Add the user's own repositories when available to tune profiles without making the product dependent on one codebase.

Measure: top-k evidence relevance, citation correctness, unsupported claim rate, cold/incremental indexing time, peak RAM, disk growth, query latency, recovery after interrupted indexing, and installation/maintenance effort. For model routing later, replay historical/representative tasks and compare success, regressions, retries, latency and complete cost per successful task. Include local model runs on the RTX 5070 target system, measure routing overhead, and require a conservative fallback for low-confidence or high-impact tasks.

## 8. Primary references

- Orchestrator [repository](https://github.com/OrchestratorInc/agent-orchestrator) and [installation/CLI docs](https://github.com/OrchestratorInc/agent-orchestrator/blob/main/frontend/src/docs/content/installation.mdx)
- [Codebase Memory MCP](https://github.com/DeusData/codebase-memory-mcp)
- [sqry v33.0.1](https://github.com/verivus-oss/sqry/tree/v33.0.1) and [release](https://github.com/verivus-oss/sqry/releases/tag/v33.0.1)
- [SatoriDB](https://github.com/nubskr/satoriDB)
- [Satori code intelligence](https://github.com/ham-zax/satori), [product guide](https://github.com/ham-zax/satori/blob/master/docs/PRODUCT_GUIDE.md), and [benchmarks](https://github.com/ham-zax/satori/blob/master/docs/BENCHMARKS.md)
- [Serena](https://github.com/oraios/serena)
- [SCIP organization](https://github.com/scip-code)
- [Graphiti](https://github.com/getzep/graphiti)
- [vLLM Semantic Router](https://github.com/vllm-project/semantic-router)
- [RouteLLM](https://github.com/lm-sys/RouteLLM)
- [LangGraph persistence docs](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Ollama OpenCode integration](https://github.com/ollama/ollama/blob/main/docs/integrations/opencode.mdx)
- [pgvector](https://github.com/pgvector/pgvector)
- [Zoekt](https://github.com/sourcegraph/zoekt)


