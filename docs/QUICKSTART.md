# Quick start

Open Engine provides local repository indexes and connects them to OpenCode and Codex through MCP. OpenCode is the day-to-day coding workspace; Codebase Memory and sqry supply repository search and structure to both coding agents.

## Before you start

- Windows 10 or 11
- Python 3.11 or newer
- Git installed and available in PowerShell
- [Codebase Memory MCP](https://github.com/DeusData/codebase-memory-mcp#quick-start) for content indexing and keyword search
- [sqry v33.0.1](https://github.com/verivus-oss/sqry/releases/tag/v33.0.1) for symbol and relationship search (optional)

Run `open-engine doctor` to see which required tools are available. A tool marked `OPTIONAL MISSING` can be added later; it only disables that tool's search mode.
`open-engine` is the current command name. The older `engos` command remains as a compatibility alias.

## Start the dashboard

From the Open Engine folder, run:

```powershell
python -m pip install -e .
open-engine doctor
open-engine serve --open
```

The dashboard opens at `http://127.0.0.1:8765`. It is available only on this computer. Leave the PowerShell window open while using it. Press `Ctrl+C` there to stop it.

If `open-engine` is not recognized in a new PowerShell window, use `python -m engineering_os.cli` followed by the same command. For example: `python -m engineering_os.cli serve --open`.

## Add and prepare a repository

1. Select **Add repository**.
2. Enter a short workspace name and the path to an existing Git checkout.
3. Select **Index content**. This prepares code, documentation, tests, and project structure for keyword search and the overview.
4. Select **Index symbols** if you also want symbol and relationship search.
5. Wait until the activity panel says the index is ready.

You can prepare the same checkout from PowerShell instead:

```powershell
open-engine repo add my-project E:\path\to\checkout
open-engine connect my-project
open-engine index my-project
open-engine structural index my-project
open-engine work my-project
```

`open-engine connect` adds project-scoped Codebase Memory MCP settings for Codex and OpenCode. It creates `.codex/config.toml` and `.opencode/opencode.json` in the checkout, so those config files may be committed or ignored according to your team's preference. Existing MCP entries are preserved when they can be merged safely; an existing OpenCode JSONC config is left for manual setup rather than overwritten. OpenCode exposes this server's real tools directly instead of routing them through Code Mode's dynamic search. Open Engine supplies the registered project name to the MCP bridge, which fills and pins the required project argument on tool calls. Codex must trust the checkout before it loads project settings; restart the agent after connecting. OpenCode reads its project MCP config when you open the checkout.

The structural index is optional and needs sqry. `open-engine work` opens the registered checkout in OpenCode; `open-engine codex my-project` opens the same checkout in the Codex CLI. The dashboard's **Open in OpenCode** and **Open in Codex** buttons launch separate coding sessions. Indexing stays on this computer. It reads the repository and writes index data; it does not edit source files. The first index can take a while for a large repository. Leave the dashboard server running so you can see progress, and avoid starting the same index twice.

Content indexing defaults to Codebase Memory's `moderate` mode, which filters common generated and vendored content while building semantic search. Use `open-engine index <repo> --mode full` when you need the broadest index, or `--mode fast` for filtered indexing without semantic vectors.

## Search

- **Keyword (start here):** Finds words, error text, and code names in the content index.
- **By meaning (experimental):** Uses local semantic retrieval. Verify its results in the source; it scored below keyword search in the current fixture evaluation.
- **Symbols and links:** Finds structural code facts through sqry. Build the symbol index first. Example query: `kind:method AND name:include_router AND lang:python`.

Search results are evidence to inspect, not a complete explanation of the repository. Open **View overview** for a quick map or **Open detailed repository explorer** for CBM Lens.

## Connect models

For a GPU PC running Ollama on your Tailscale network, follow [Remote GPU LLM setup](REMOTE_GPU_LLM.md). It configures OpenCode once for all repositories on the laptop while keeping their files and tool execution local.

- **Codex / ChatGPT:** In OpenCode, run `/connect`, choose **OpenAI**, and sign in with ChatGPT. Then run `/models` and select a coding model. This is a separate OpenCode sign-in, even if Codex CLI is already signed in. See OpenCode's [provider guide](https://opencode.ai/docs/providers) for current sign-in and model details.
- **Ollama on the GPU PC:** Follow [Remote GPU LLM setup](REMOTE_GPU_LLM.md). OpenCode and repository tools run on the laptop; inference runs on the GPU PC over Tailscale. Both computers must be signed in to the same tailnet, and the host must run its remote-access script.
- **Codex CLI:** The Codex CLI and OpenCode are separate coding sessions. Run `open-engine connect my-project` to make the content index available to that checkout's Codex and OpenCode sessions. The current connection adds Codebase Memory; sqry search remains available in Open Engine and is not passed to the agents as an MCP server. Run `codex login` if `open-engine doctor` reports that sign-in is needed. `open-engine codex my-project` launches Codex at the registered checkout.

Open Engine exposes Codebase Memory as an MCP server to the connected checkout. Its tools let the agent look up relevant source, structure, and relationships; they do not automatically insert the entire repository into a prompt. Ask the agent to search for the task's evidence, inspect the returned files, and cite repository paths in its plan. OpenCode's [MCP guide](https://opencode.ai/docs/mcp-servers) explains how these tools are presented to the active coding session.

The repository root [AGENTS.md](../AGENTS.md) gives Codex and OpenCode practical instructions for choosing these tools, checking index freshness, and verifying results in source files.

The current setup does not switch models automatically. Choose the model in OpenCode; use Codex for complex or uncertain work and a local model for small, bounded tasks only after verifying its tool-use quality. Automatic routing will be added only after local models are measured on representative tasks.

## If something is unavailable

- `open-engine doctor` reports whether Git and the content indexer are installed and where they were found.
- The dashboard's **Available tools** card shows which local search tools it detected.
- If **Index content** is disabled, install Codebase Memory MCP using its [official Windows quick start](https://github.com/DeusData/codebase-memory-mcp#quick-start), then restart the dashboard.
- If **Index symbols** is disabled, install sqry or set `ENGOS_SQRY_BIN` to its executable, then restart the dashboard.
- Current search quality was checked on small public fixtures. The user's large monorepo and RTX 5070 machine have not yet been evaluated in this workspace.

