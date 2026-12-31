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

## Parity (R197): every place the runner treats Claude specially
Source: `grep -n "== 'claude'\|!= 'claude'" agent_runner/*.py` (the 'claude' provider/agent checks), 2026-12. agy facts are from the Status section above (not re-run: agy is not installed on this machine). Verdicts: **yes** agy can match, **partly**, **no**, **n/a** (Claude-only by nature). Gap ids point to the queued tasks below.

| Place (file:line) | What Claude gets | Can agy match? | Gap |
|---|---|---|---|
| claude_use.py:27,44,86 | Claude account/API-use switch, per-run `agent` = claude | n/a: agy has one Google account | – |
| claude_use.py:69,87; fallback.py:131,144,173 | fallback picks a free Claude login / model when capped | partly: agy has two pools (Gemini, Claude+GPT) from `agy usage` | G1 |
| fallback.py:79,426 | cap text read from a session (`cap_text`), cap parked per login (`cap_key`) | partly: parse `agy usage` 0% + reset time instead of text | G1 |
| until.py:191,207 | wait until usage reset for Claude | yes: `agy usage` gives reset time | G1 |
| watch_usage.py:297 | usage watch (Claude usage dialog, remote control) | yes for usage via `agy usage`; remote dialog n/a | G1 |
| vitals.py:1427 | host vitals push only for Claude projects | n/a | – |
| control.py:915; control_settled.py:454 | control chat: live tell/change into a running session, resume (`st['last'] != 'claude'`) | partly: `-c ID` resume and `--input-format stream-json` stdin; unproven live injection | G2 |
| config.py:491,525 | pinned login `claude@work:opus` | no: one login only | – |
| config.py:514,550,562,571,931,1216 | bare model = Claude, `prov:model` for others, provider list | yes: already handled by `CLI_PROVIDERS` | – |
| login.py:94,187-194,348-362,414-425; provider_login.py:48-155; setup.py:512; setup_models.py:61-187 | Claude login form / terminal login / setup choice | yes: `agy login --no-browser` (URL + pasted code), `--status` | G3 |
| agents_here.py:88 | agents-here table: Claude 'unchecked' | yes: `agy login --status` | G3 |
| cost/token counts (session cost, from Claude stream) | cost and tokens | partly: `usage` has tokens, no cost | G4 |
| effort, slash commands (not `== 'claude'` hits; read from code paths that build the Claude command) | `--effort`, `/commands` | effort yes (`--effort none..max`); slash commands no | G4 |

All 32 grep hits above are covered (claude_use 5, config 12, control 2, fallback 5, login 8, provider_login 3, setup 1, setup_models 7, until 2, vitals 1, watch_usage 1, agents_here 1).

## Gaps queued
- G1: usage caps/fallback/until for agy via `agy usage` (antigravity.py, fallback.py, until.py; test_antigravity.py)
- G2: control chat and resume (`-c`) for agy sessions (control.py, control_settled.py; test)
- G3: agy login form and agents-here status (provider_login.py, agents_here.py; test)
- G4: token counts and `--effort` for agy sessions (antigravity.py; test)
