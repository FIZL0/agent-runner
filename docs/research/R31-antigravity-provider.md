# R31: Antigravity CLI as a model provider

## Status: host check done (F742, 2026-12-11)
`ssh ryha` does not resolve; the host is `ssh omarchy-desktop` (user ryha, in ~/.ssh/config). Observed there:

- **Install**: `~/.local/bin/agy`, version `1.5.29`. Subcommands: `install`, `update`, `login`, `logout`, `models`, `usage`, `acp` (Agent Client Protocol stdio server), `conversations`, `mcp`, `plugin`, `remote-control`.
- **Non-interactive run**: `agy -p "<prompt>"` (`--print`). Useful flags: `--model`, `--effort none|low|medium|high|xhigh|max`, `--dangerously-skip-permissions`, `--mode accept-edits|auto|plan`, `--print-timeout`, `--sandbox`, `--add-dir`, `-c`/`--conversation ID` to resume, `--json-schema`.
- **Output format**: `--output-format text|json|stream-json`. `json` gives one object:
  `{"conversation_id":…,"status":"SUCCESS","response":"hi\n","duration_seconds":3.5,"num_turns":1,"usage":{"input_tokens":12253,"output_tokens":23,"thinking_tokens":21,"cache_read_tokens":0,"total_tokens":12276}}`.
  `stream-json` is NDJSON: an `init` event (cwd, tool list, `permission_mode`), then `step_update` events. `--input-format stream-json` takes one message per stdin line.
- **Login**: Google account. `agy login` (browser) or `agy login --no-browser` (prints a URL, paste back the code); `agy login --status` exits 0 if signed in, 1 if not. Config in `~/.config/antigravity`. No API-key env var was seen in the help.
- **Models** (`agy models`, id then label): `gemini-4-neon-{low,medium,high,xhigh}`, `gemini-4-carbon-{low,medium,high}`, `gemini-4-hydrogen-{low,medium,high,xhigh}`, `gemini-pro-orchestrator{,-neon,-argon}`, `claude-opus-5-5-{low,medium,high}`, `claude-sonnet-5-5-{low,medium,high}`. So 'neon' is a model family.
- **Usage limits** (`agy usage`, tab-separated: pool, window, % remaining, reset time):
  `Gemini Models  Weekly Limit Remaining  77%  2026-12-17T04:06:48Z`, `Five Hour Limit Remaining 100%`; a second pool `Claude and GPT models` with the same two windows.

## How providers work here (read from code)
- `config.PROVIDERS = (claude, copilot, codex, gemini, ollama)`; non-claude roles run through the harness loop (`agent_runner/harness.mjs`), which drives the provider via pi ids (`login.PI_IDS`).
- So a provider is a harness backend plus a login kind, not a CLI wrapper.

## Recommendation
Antigravity is an agent CLI (its own tools, its own loop), with no API key the harness could call. Build it as a CLI session kind, like the Claude CLI: run `agy -p --output-format stream-json --dangerously-skip-permissions --model <id>` in the worktree, read `response`/`usage` from the result, check login with `agy login --status` (park under Needs you on exit 1), and read limits from `agy usage` (park until the reset time at 0%). Filed as a follow-up.
