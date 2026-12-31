# F890f: ollama and [models.providers] over ACP via opencode acp

Did:
- `agent_runner/acp_opencode.py`: `opencode acp` (PATH, else npm-installed under ~/.cache/agent-runner/opencode),
  given its whole config in OPENCODE_CONFIG_CONTENT: one OpenAI-compatible provider (ollama at OLLAMA_HOST or
  127.0.0.1:11434, or the [models.providers] entry), `enabled_providers` = it alone, `model` = provider/model.
  OpenCode's own logins are kept out: private XDG_DATA_HOME (its auth.json), OPENCODE_CONFIG* dropped, every
  *_API_KEY dropped (acp.agent_env); an own provider's key goes as AGENT_RUNNER_PROVIDER_KEY, referenced as
  `{env:...}` in the config.
- Small hooks outside the task's files, needed for routing: `acp.on_acp` takes providers, `slots.backend_for`
  passes `C.providers`, the ACP backend passes `--providers` JSON, `acp.main` starts opencode for these models.
- `tests/test_acp_opencode.py` with a fake agent; test_acp, _agy, _codex, _control still pass.

**Not verified**
- End to end D task on ollama: the ollama server is not running and no model is pulled on this machine
  (`ollama list`: could not connect; ~/.ollama/models has no manifests); opencode is not installed either.
- That real opencode honours `enabled_providers` and the `model` key from OPENCODE_CONFIG_CONTENT in acp mode:
  taken from OpenCode's config docs, not run.
