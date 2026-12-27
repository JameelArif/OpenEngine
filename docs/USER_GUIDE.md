# Engineering OS user guide

Engineering OS helps you connect local Git checkouts to repository search and coding agents. The index stays on your machine. Codex and OpenCode can ask the index for relevant evidence when they work; Engineering OS does not send the entire repository into every prompt.

## Your first working session

The dashboard is running at <http://127.0.0.1:8765>. Start it later with:

```powershell
engos serve --open
```

Then follow this sequence:

1. **Check setup.** Run `engos doctor`. It reports Git, Codebase Memory, sqry, OpenCode, Codex sign-in, and the local Ollama service.
2. **Add your checkout.** In the dashboard choose **Add repository**, enter a short name, and enter the path to an existing local Git checkout. This does not clone or edit its source.
3. **Connect coding agents.** Choose **Connect agents** on that repository. This adds project-level MCP settings for Codebase Memory to Codex and OpenCode. Codex only loads project settings for a trusted checkout; trust it and reopen Codex. Reopen the checkout in OpenCode too.
4. **Build the content index.** Choose **Index content**. This makes source, docs, tests, and project structure searchable through Codebase Memory.
5. **Build the symbol index.** Choose **Index symbols** if you want AST-aware symbol and relationship search through sqry.
6. **Start work.** Choose **Open in OpenCode** or **Open in Codex**. Use either agent as its own session. Ask it to search for the relevant code, inspect the returned source, and verify its claims against files and tests.

PowerShell equivalent (replace the example name and path):

```powershell
engos repo add my-project E:\Projects\my-project
engos connect my-project
engos index my-project
engos structural index my-project
engos work my-project
```

Use `engos codex my-project` to open the same checkout in the Codex CLI. You can also use `engos repo list` to see registered checkouts and `engos status my-project` to see content-index readiness.

## Search modes

| Mode | Good for | Needs |
| --- | --- | --- |
| Keyword | Exact words, identifiers, error messages, filenames | Content index |
| By meaning | A rough natural-language description of behavior | Content index; experimental, verify every result |
| Symbols and links | Function/class definitions and structural queries | sqry symbol index |

Start with keyword search. Example: `engos search my-project register_repository`.

Semantic example: `engos search my-project "where repository paths are registered" --semantic --limit 5`. It can return related code, but quality is experimental and results are not proof.

Structural example: `engos structural query my-project "kind:function AND name:register_repository"`. This is sqry's query language. The dashboard's structural search uses the same engine.

Other useful commands:

```powershell
engos architecture my-project
engos trace my-project register_repository --direction both --depth 2
engos structural status my-project
engos explore --open
```

`architecture` shows the indexer's static repository map. `trace` follows indexed callers/callees. `structural status` reports sqry coverage and freshness. `explore` opens Codebase Memory's detailed CBM Lens graph and source explorer.

## What the tools do

### Engineering OS commands

- `doctor` checks local prerequisites and provider/runtime availability.
- `repo add`, `repo list`, and `repo remove` manage paths in Engineering OS's user-local registry. `repo remove` unregisters a path; it leaves source and indexes alone.
- `connect <repo>` writes `.codex/config.toml` and `.opencode/opencode.json` MCP configuration in that checkout. It does not sign in to a model provider. Existing config is preserved where it can be merged safely; JSONC conflicts are reported for manual setup.
- `index <repo>` builds or refreshes the Codebase Memory content and relationship graph.
- `status <repo>` reports content-index state and coverage information.
- `search <repo> <query>` runs keyword search; adding `--semantic` uses the indexer's experimental semantic retrieval.
- `architecture` and `trace` ask Codebase Memory for a repository overview and call relationships.
- `structural index/status/query` build, inspect, and query sqry's AST symbol graph. sqry data is stored in the checkout's `.sqry/` folder. `--force` rebuilds that graph.
- `serve` runs the local dashboard. Stop it with Ctrl+C in that terminal.
- `explore` starts CBM Lens, the upstream detailed repository explorer.
- `work` and `codex` launch separate coding sessions in a registered checkout.
- `mcp` is the local server command called by Codex/OpenCode. Usually you do not run it yourself.

### Codebase Memory tools available to agents

After **Connect agents**, the MCP server exposes these tools:

| Tool | What it does |
| --- | --- |
| `index_repository` | Builds or refreshes the knowledge graph and reports coverage gaps. Large jobs can be asynchronous. |
| `search_graph` | Finds indexed symbols with keyword/BM25, name filters, or semantic search. Results can include paths, lines, and relationships. |
| `query_graph` | Runs read-only Cypher for multi-hop or aggregate graph questions. Results are paged and bounded. |
| `trace_path` | Follows callers, callees, data flow, and cross-service paths. |
| `get_code_snippet` | Reads source for a symbol returned by search, with bounded paging for large code. |
| `get_file_outline` | Lists declarations in one repository-relative file. |
| `get_graph_schema` | Shows indexed node/edge types; full diagnostics also show queryable properties. |
| `compare_graphs` | Compares indexed snapshots and reports added/removed symbols and links. |
| `get_architecture` | Builds a bounded static architecture summary. It does not prove runtime behavior. |
| `search_code` | Searches text with graph-ranked context. Use ordinary file reads for exact comments, configs, or literals. |
| `list_projects` | Lists projects known to Codebase Memory, with optional graph statistics. |
| `delete_project` | Deletes a project from Codebase Memory's index, including its ADR store. It does not delete the source checkout. |
| `index_status` | Reports index readiness, counts, root path, watch state, and known coverage gaps. |
| `check_index_coverage` | Checks whether requested files/scopes appear indexed and fresh. A clean result is not proof of total coverage. |
| `detect_changes` | Maps a Git diff to changed files and related indexed symbols. |
| `manage_adr` | Outlines, reads, or replaces an Architecture Decision Record in the indexer's ADR store. |
| `ingest_traces` | Records observed runtime call paths so they can be distinguished from static possibilities. |

## Models and provider connections

Engineering OS does not select models automatically.

- **Codex CLI:** `engos doctor` checks sign-in. If needed, run `codex login`. Then open a connected checkout using `engos codex <repo>` or the dashboard button.
- **OpenCode with a hosted provider:** Open a connected checkout and use `/connect`, then `/models` to choose a model.
- **OpenCode with Ollama:** Install/start Ollama on the machine that will run inference, install a coding model there, then select it in OpenCode. Engineering OS only checks whether the local Ollama API responds and how many models it lists.

Indexing and retrieval run locally. The meaning-search mode uses the indexer's bundled code embeddings; it does not use your selected coding LLM. sqry is available through the Engineering OS dashboard and CLI, but is not currently passed to agents as an MCP tool.

## Keep results trustworthy

- Re-index after meaningful source changes. An index is a snapshot and can lag behind the checkout.
- Open the returned file and verify the current source before changing code.
- Treat relationship results as indexed/static evidence. Dynamic behavior, runtime configuration, generated code, and unsupported parsers can be missing.
- Ask the agent to list the source files and tests it used. A tool result is evidence to inspect, not a guarantee that the repository is fully understood.
- Use `engos repo remove` only when you want to remove a checkout from the Engineering OS list. Use `delete_project` only when you specifically want to remove its Codebase Memory graph/ADR data.
