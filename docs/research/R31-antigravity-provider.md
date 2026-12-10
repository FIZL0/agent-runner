# R31: Antigravity CLI as a model provider

## Status: host check not done
`ssh ryha` fails here ("Could not resolve hostname ryha"); no `agy`/`antigravity` binary on this machine. So install, login, model list (is 'neon' one), output format and usage limits are **unverified**; nothing below about the CLI itself is observed.

## How providers work here (read from code)
- `config.PROVIDERS = (claude, copilot, codex, gemini, ollama)`; non-claude roles run through the harness loop (`agent_runner/harness.mjs`), which drives the provider via pi ids (`login.PI_IDS`: copilot→github-copilot, codex→openai-codex, gemini→google).
- Login: `login.py` has `ENV_KEYS` (gemini = `GEMINI_API_KEY`) and `HOW` labels (device code, ChatGPT sign-in, API key). Models named `provider:model`; tier map at config.py ~360.
- So a provider is a harness backend plus a login kind, not a CLI wrapper. Antigravity as a CLI agent doesn't fit that shape unless it exposes an API/key the harness can call.

## Recommendation
Do not add code before the host check. Two routes once known:
1. If the CLI exposes a model API via Google account/API key: treat as a `gemini`-like provider (new entry in PROVIDERS, tier map, HOW/ENV_KEYS, `--as` logins).
2. If it is only an agent CLI: add a one-shot wrapper kind (non-interactive `agy -p`-style run, parse its output) used like `feed.harness_once`, not the full harness loop.

## Next step
Someone with access to ryha runs: `agy --help`, the non-interactive flag, login status, model list (look for 'neon'), a sample run with JSON output, and usage-limit messages; paste into this file. Follow-up filed: see plan.
