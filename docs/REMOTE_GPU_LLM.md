# Use the GPU PC's Ollama model from this laptop

This setup keeps the coding workspace on the laptop and sends model requests to Ollama on the GPU PC over Tailscale.

| Runs on the laptop | Runs on the GPU PC |
| --- | --- |
| OpenCode, repository files, terminal commands, and editor tools | Ollama inference for `gpt-oss:20b`, `qwen2.5-coder:14b`, and other installed models |

OpenCode reads and edits the laptop checkout. It sends the prompt and relevant code to the GPU PC for inference; Ollama does not mount or directly operate on the laptop's files. This feels like a coding agent workflow, but model quality and tool-call reliability depend on the local model.

## 1. Enable the GPU PC endpoint

On the GPU PC, follow the README supplied with its setup:

1. Run `tailscale up` and sign in to the same Tailscale network that the laptop will use.
2. Run `Enable-RemoteAccess.ps1` as instructed. Keep Ollama reachable only through the intended Tailscale access rules.
3. Run `Test-LLMApi.ps1` and confirm the model `qwen2.5-coder:14b` responds.
4. Copy the HTTPS API base URL from the setup notes. Keep any endpoint specific to your tailnet in your user-level OpenCode config rather than committing it to a repository. Ollama does not require an API key in this setup.

Do not expose Ollama's port directly to the public internet.

## 2. Connect the laptop

Install Tailscale on the laptop, sign in to the same network, and confirm the GPU PC appears in `tailscale status`.

Set the endpoint as a user environment variable in PowerShell:

```powershell
[Environment]::SetEnvironmentVariable(
  'OPENENGINE_OLLAMA_BASE_URL',
  'https://YOUR-GPU-PC-TAILNET-NAME.ts.net/v1',
  'User'
)
```

Close and reopen VS Code or OpenCode after setting it so the app receives the new variable. Test the OpenAI-compatible model-list endpoint:

```powershell
$base = [Environment]::GetEnvironmentVariable('OPENENGINE_OLLAMA_BASE_URL', 'User').TrimEnd('/')
Invoke-RestMethod -Uri "$base/models"
```

After the model list succeeds, confirm generation from the laptop:

```powershell
$body = @{
  model = 'qwen2.5-coder:14b'
  messages = @(@{ role = 'user'; content = 'Reply with exactly: API_OK' })
  max_tokens = 16
  stream = $false
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
  -Uri "$base/chat/completions" `
  -Method Post `
  -ContentType 'application/json' `
  -Body $body
```

## 3. Configure OpenCode once for all laptop repositories

OpenCode reads user-wide configuration from `%USERPROFILE%\.config\opencode\opencode.json`. Create that file if it does not exist. If it already exists, merge the `providers` and `model` entries below into it so you keep your other settings:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "ollama/gpt-oss:20b",
  "providers": {
    "ollama": {
      "settings": {
        "baseURL": "{env:OPENENGINE_OLLAMA_BASE_URL}"
      }
    }
  }
}
```

Open a repository on the laptop in OpenCode. The current default is `ollama/gpt-oss:20b`; the laptop smoke check confirmed that it executed a repository file-read tool call. `ollama/qwen2.5-coder:14b` is also available in `/models` and passed a direct chat completion, but one OpenCode probe returned tool-call-shaped text instead of executing the tool. Select Qwen manually for bounded work that does not depend on agent tools, and keep evaluating it before using it for autonomous edits. The `qwen2.5-coder:3b` ID in the host's sample completion is only a connectivity probe.

OpenCode supports pointing its Ollama provider at a remote base URL; see its [Ollama provider instructions](https://opencode.ai/docs/providers/#ollama). The user-wide config makes these models available from all laptop repositories, while each repository remains local to the laptop.

For a repository registered with Open Engine, run `open-engine connect <repo-name>` once to make its Codebase Memory search tools available in OpenCode. That gives the agent a way to look up repository evidence; it does not upload or permanently copy the entire checkout to the GPU PC.

## What this does and does not connect

- OpenCode sends generation requests to the GPU PC and performs repository and terminal actions on the laptop.
- The GPU PC does not need a copy of each laptop repository for this workflow.
- This is not a Codex login. The local Qwen model does not become an OpenAI account model.
- The host currently reports an OpenAI-compatible **chat** API. OpenCode supports this remote Ollama setup. Direct Codex CLI compatibility has not been verified; Codex custom providers use a Responses API configuration, so a chat endpoint alone does not establish compatibility. See the [Codex configuration reference](https://developers.openai.com/codex/config-reference/).
- The GPU model is not identical to Codex. Start with a small change, review its plan and diff, and confirm it ran commands in the laptop checkout. Model and tool-call quality need evaluation on representative repository tasks.

The laptop is joined to the tailnet. `/v1/models` returned the host's model list, and a direct `qwen2.5-coder:14b` completion returned `API_OK`. OpenCode discovers both Qwen and GPT-OSS. A simple GPT-OSS agent prompt successfully read a local file; a Qwen prompt emitted a tool-call-shaped response as text. Evaluate both on small tasks before trusting autonomous edits.

## If it does not connect

1. On both machines, confirm they are signed in to the same Tailscale network.
2. On the laptop, check that `OPENENGINE_OLLAMA_BASE_URL` is set and that `Invoke-RestMethod "$base/models"` responds.
3. On the GPU PC, rerun `Test-LLMApi.ps1` and verify the model is available.
4. If `tailscale ping cyber` works but `/v1/models` returns HTTP 403, check the GPU PC's `tailscale serve status` and the tailnet access rules for laptop-to-host TCP port 443. Tailscale Serve follows the tailnet's access rules; see [Tailscale Serve access control](https://tailscale.com/docs/features/tailscale-serve).
5. Confirm the base URL includes `/v1` and restart OpenCode after changing its config or environment variables.
