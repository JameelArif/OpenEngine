# Product Requirements Document

**Status:** Working baseline, 2026-12-26  
**Product name:** Engineering OS (temporary)

## 1. Product goal

Give a developer one place to work across different software repositories, understand cross-application behavior, and delegate engineering work to the most suitable available agent/model. The platform should preserve useful, verifiable discoveries per repository and control cost without lowering engineering quality below an agreed bar.

## 2. Priorities

1. Engineering quality comparable to capable coding agents on the tasks we choose to automate.
2. Make effective use of available local models and deterministic tools.
3. Preserve repository understanding and verified engineering knowledge across sessions.
4. Minimize cost per successfully completed task, including retries and verification.
5. Provide a coherent daily workflow through one interface.

Quality and cost are measured together. A cheap first attempt that causes repeated retries is not a cost saving. The goal is to reduce unnecessary paid usage while keeping hard or high-impact work on capable agents. Routing must be based on measured task performance and repository impact, not on simplistic prompt-size or keyword rules.

## 3. Users and use cases

**Primary user:** a developer working across one or more repositories and using a mix of local and hosted models, initially on Windows.

The platform should answer questions such as:

- What applications, packages, services, and infrastructure are in this repository?
- How does a feature or business flow work end to end?
- Where is a business rule implemented, and what evidence supports that answer?
- What components and tests may be affected by a proposed change?
- What has previously been established about this area, and is that knowledge still current?
- Which available agent/model should work on a task, at what cost and with what verification?

The product must work across unrelated repositories and stacks. Repository-specific profiles and knowledge are isolated, while the same provider/model catalog and workspace can be reused across projects.

## 3.1 What “understand the repository” means

The system builds and maintains an evidence-linked working model of each repository. It should cover, as supported by the language and available evidence:

- Repository map: applications, services, packages, languages, frameworks, manifests, build/deployment configuration and dependencies.
- Code structure: files, symbols, definitions, references, calls, imports, data flow and likely affected tests.
- Search context: exact text/BM25, structural graph queries and local semantic embeddings. Embedding model/version and indexed snapshot are recorded; vector matches are retrieval candidates, not proof.
- Functional behavior: routes, APIs, database entities, events/queues, scheduled jobs, user journeys and cross-application/service flows.
- Business context: domain entities, business rules, feature behavior and architecture decisions grounded in source, tests, documentation, issue/PR history or user-provided material.
- Bug knowledge: known issues, failure reports, stack traces/logs the user provides, regression tests, fixes and related commits, linked to the affected code and marked with provenance/freshness.
- Change history: what changed between commits, which claims and relationships may have become stale, and what evidence is missing.

“Complete understanding” is a direction, not a guarantee that every dynamic behavior can be inferred from static source. The UI must report indexed scope, unsupported or skipped areas, evidence strength, stale knowledge and unresolved questions. Runtime traces, issue history and business documentation can improve coverage when explicitly connected.

## 4. Scope by milestone

### Milestone 1: Repository Intelligence Engine

- Index a local Git checkout without hosted AI calls.
- Discover repositories, packages/apps, languages, manifests, source symbols, references, configuration and useful documentation.
- Persist index data through process restarts and associate derived facts with a repository commit and source locations.
- Support exact text/symbol search and natural-language retrieval. Semantic indexing may use a local embedding model; benchmark it on the intended RTX 5070 runtime system.
- Return answers with file paths, line ranges, evidence snippets, and an explicit uncertainty state. A search result is not itself proof of a business rule.
- Re-index changed files incrementally where the selected component supports it; detect branch/commit changes and recover safely from interrupted indexing.
- Preserve user-verified discoveries separately from disposable derived indexes. Mark knowledge stale when supporting source changes.
- Report indexing duration, resource use, retrieval quality and evidence coverage on a reproducible evaluation set.

### Milestone 2: Business intelligence and memory

Extract entities, user journeys, rules, decisions and cross-service flows. Every extracted claim must retain provenance, confidence, observation time and a freshness state. Support correction, supersession and historical lookup.

### Milestone 3: Agent integrations

Integrate local and authorized hosted coding-agent/model interfaces behind adapters. Support OpenCode/Ollama, OpenAI Codex, Claude Code, and additional providers through standard protocols such as OpenAI-compatible APIs and MCP where appropriate. Keep repository data and configuration isolated per project. Do not store provider credentials in repository files. Keep manual agent/model selection available. Provide one primary, Cursor-like day-to-day environment so the user does not have to manage disconnected tools.

### Milestone 4: Decision engine

Select an execution strategy using task intent, repository impact, model/tool capability, measured success on comparable tasks, expected total cost and latency. Use local models for task classes they have demonstrated they can complete reliably. Route uncertain, novel, cross-application, or high-impact changes to a capable hosted coding agent. Escalate when evidence shows a risk or capability gap. Log the basis for decisions and allow a user override. Never silently spend beyond configured limits.

The user can operate in three modes: **Recommend** (show the suggested model and reasoning without dispatch), **Auto** (dispatch under the configured policy and budget), and **Manual** (the user picks the provider/model). The capability catalog must be extensible to local runtimes, APIs and coding-agent clients, including Ollama, LM Studio, vLLM, OpenAI/Codex, Anthropic/Claude Code, GitHub Copilot and future compatible providers. A provider is supported through a documented native adapter or compatible protocol; the system must not imply every proprietary subscription exposes a reusable API.

### Milestone 5: Engineering workflow

Add plans, isolated worktrees, edits, verification, recovery, and pull request preparation/pushing. Keep merging behind explicit user approval by default; allow a trusted, low-risk auto-merge policy to be configured later.

### Milestone 6: Unified experience

Provide repository exploration, evidence-backed answers, agent activity, cost/quality outcomes and memory management in a consistent interface.

## 5. Non-goals for Milestone 1

- Autonomous code changes, commits, or pull requests.
- Hosted embedding or answer-generation calls as a requirement for indexing.
- Building a custom parser, language server, vector database, agent desktop or model router before evaluating existing projects.
- Treating generated summaries or inferred edges as verified facts.

## 6. Product requirements

### Evidence and correctness

- Each repository answer must cite indexed evidence or say that evidence was not found.
- Distinguish directly observed facts, derived relationships and model-generated hypotheses.
- Include source commit/hash and source location in persisted claims.
- A changed or removed source must invalidate or stale affected derived claims; verified human knowledge is preserved with a visible stale marker.
- Rebuilds must be repeatable and recoverable.
- Show coverage by repository/path/language and identify skipped, unsupported, stale or low-confidence areas. Never label an index as a complete understanding when coverage is unknown.
- Ground business-flow and bug explanations in source, tests, docs, issue/PR evidence or supplied logs, and show which evidence supports each claim.

### Cost and privacy

- Repository indexing and structural queries must work offline after software/dependency installation.
- Do not send source contents to external services without an explicit configured integration.
- Record model/provider, tokens or available usage measures, latency, retries and outcome for later cost-per-success analysis.
- Enforce configurable provider budgets before any future automated execution.

### Usability

- A developer can add and switch between multiple local checkouts, inspect each index, ask a question and open cited source.
- Uncertain answers are visibly uncertain and identify missing evidence.
- Common navigation/search paths should remain useful if embeddings or LLM providers are unavailable.
- Setup is short and guided, with a curated, working configuration that covers the required capabilities. The number of components is determined by coverage needs; the user should not have to experiment with routers or stitch together disconnected UIs.
- Show the selected agent/model, reason for the choice, estimated or actual usage, and an easy override.

### Operations

- One developer can install, run, back up, restore and remove the initial system on Windows.
- Keep persistent data local by default and document its location and export format.
- Components should have clear boundaries and documented licenses.

### Intelligent routing requirements (Milestone 4)

- Establish a task benchmark from representative work in the actual monorepo, labeled by impact, complexity, required tools, and acceptable outcomes.
- Compare local and hosted agents on the same tasks. Record successful completion, regressions, retries, latency, token/cost usage, and verification results.
- Only route a task class to a local model when its measured success rate meets an agreed threshold. If classification confidence is low, repository impact is unclear, or the change touches critical workflows, choose a capable hosted agent or ask the user.
- Do not call an extra paid model just to classify every task unless replay results show that the quality gain exceeds its routing cost. Prefer cheap deterministic signals and cached repository intelligence when sufficient.
- Put budgets and provider limits in the route decision. Explain and log every route; support user override.
- Treat subscriptions, provider APIs, and usage caps as separate integrations; never assume a subscription includes unrestricted API access.
- Maintain a capability registry per model/agent: supported tools/protocols, context limits, language/task strengths, privacy constraints, cost/usage data when available, and observed success on our evaluation tasks.
- Recommend a concrete model/agent for each prompt and explain the fit. In Auto mode, use the same signals to dispatch, then verify the result and escalate when the selected capability fails.
- Let the user add providers through native adapters or standard protocols and mark unavailable capabilities clearly rather than silently substituting a different provider.

## 7. Milestone 1 acceptance criteria

Milestone 1 is accepted only when, on a defined evaluation suite containing more than one representative repository (and optionally the user's large monorepo when available):

1. A clean install builds an index without paid AI calls.
2. A restart preserves the index and verified discoveries.
3. A representative set of cross-application relationships is found with source evidence.
4. Natural-language retrieval returns relevant source-backed results, with quality measured against a manually reviewed query set.
5. Answers cite real paths and line locations from the indexed commit.
6. A controlled source change updates affected index records without a full rebuild where possible; removed files do not leave valid-looking stale results.
7. Verified discoveries survive re-indexing and are marked stale when their evidence changes.
8. Missing/ambiguous evidence is reported as uncertain rather than invented.
9. Index duration, peak memory, storage growth and retrieval quality are recorded.

Numerical performance and quality thresholds will be set after establishing a baseline on the actual repository; inventing them before seeing its size and language mix would be misleading.

## 8. Constraints and open inputs

- Build workstation: Windows 10 Pro, Core i5-6200U (2 cores / 4 threads), 15.4 GiB RAM, Intel HD Graphics 520. This is not the intended runtime target.
- Intended runtime system: powerful CPU, NVIDIA RTX 5070, 32 GiB DDR5 RAM. Exact CPU and GPU VRAM remain to be recorded. Benchmark indexing and local model quality/throughput on that system before choosing defaults.
- The user's eventual repository mix, stacks, sizes, private/public status and representative queries are not yet specified. This does not block building a repo-agnostic core; it is needed to validate project-specific quality and tune configurations.
- Existing provider subscriptions and spending limits are unknown.
- Project will be developed in a separate repository when one is created; this workspace is currently only a local project folder.

## 9. Success measures

- Retrieval precision/recall or a manually scored relevance measure on a fixed query set.
- Evidence citation accuracy and unsupported-answer rate.
- Cold and incremental indexing time, peak RAM and persistent storage.
- Task success rate and total cost per successful task once agent workflows exist.
- Escalation rate and avoidable retry rate.
- User time to find the correct implementation and tests.



