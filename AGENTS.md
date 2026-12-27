# Instructions for coding agents

These instructions apply to Codex, OpenCode, and other coding agents working in this checkout. The repository files are the source of truth. Open Engine's indexes are navigation aids and may lag behind the files.

## Work in this repository

- Start with the user's requested outcome. Inspect the relevant files and the current Git diff before changing anything.
- Keep the task focused. Do not read or index the whole repository when a targeted search can find the relevant code.
- Before editing, explain a short plan when the task spans several files or has meaningful tradeoffs. Ask before destructive actions or changes outside this checkout.
- After editing, inspect the diff and report the files changed, checks performed, and anything still uncertain.

## Use Open Engine repository tools

The connected Codebase Memory MCP provides repository context when its server is enabled in this checkout. Open Engine pins each connected MCP server to that checkout's registered project, so the agent does not need to supply or guess the `project` argument. Check the session's MCP/tool list if the tools are not visible. Do not claim to have used a tool that the session does not provide.

Choose the smallest useful tool:

| Need | Tool |
| --- | --- |
| Find code by behavior, words, or identifiers | `search_code` or `search_graph` |
| Find definitions and relationships by symbol or kind | `search_graph` |
| Follow callers, callees, or a path through the code | `trace_path` |
| See declarations in one file | `get_file_outline` |
| Read a bounded source excerpt for an indexed symbol | `get_code_snippet` |
| Get a high-level static map | `get_architecture` |
| Check whether indexed context is ready or fresh | `index_status`, then `check_index_coverage` for a specific scope |
| Relate recent Git changes to indexed symbols | `detect_changes` |

Use one focused search first, then inspect the returned source files directly before explaining behavior or editing. Search results and graph relationships are leads, not proof of runtime behavior. For exact text, configuration, or current file contents, use normal file-reading and text-search tools.

Do not call `index_repository` for every request. The content index is a snapshot and automatic watching is not enabled for this checkout. Check its status or coverage when results may be stale; refresh it only when the user asks, or when freshness is necessary for the requested task and you explain why. Indexing updates repository context, not source code. Never describe an index as covering the entire repository unless its status and coverage results support that statement; report excluded, skipped, partial, and unparseable files when they matter to the request.

Open Engine's `sqry` symbol index is available through its CLI and dashboard, but is not exposed to agents as an MCP tool. Do not invent an `sqry` MCP call. The dashboard and CLI can also search the index when needed.

Do not call `delete_project` or change/delete Architecture Decision Records through `manage_adr` unless the user specifically asks for that action.

## Provider-neutral behavior

These repository tools work with the selected model only when the coding client exposes the MCP server. The GPU-hosted Ollama model and a Codex/OpenAI model use the same laptop checkout and can use the same connected repository context. The model does not automatically re-index the checkout, and switching models does not change or move repository files.

If repository context is important, the user can ask explicitly, for example:

> Search the repository context for the request handler, inspect the source files you find, and explain the call flow with file paths. Do not edit anything yet.

When a tool is unavailable, say so plainly and continue with the repository files and tools that are available.
