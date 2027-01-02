# F882 live model lists

Did: agent_runner/model_catalog.py fetches each provider's models (copilot/codex OpenAI-style endpoint with Pi's
login token, gemini models.list with its key, ollama /api/tags, antigravity `agy models`), caches them in
~/.cache/agent-runner/models.json for a day, falls back to config.TIERS. config.model_tiers lays the tier rule
over TIERS (newest live model of the built-in id's family = id without version numbers), cache only, no network.
agents_here.providers adds a `models` list per logged-in provider (settings pickers read p.models) and starts a
background refresh when the cache is stale.

Decisions: a tier never moves to a live model older than the built-in id. Date suffixes (-0613, -2025-04-14) are
not versions. A failed refresh is retried after an hour, not on every page load. agents_here.py changed too
(outside the brief's files): the Settings pickers already read p.models from it, so this is where the live list
reaches them. Review (one-shot) findings fixed: downgrade, dates, retry storm, agy ids without digits, more tests.

Tests: tests/test_model_catalog.py with mocked endpoints; config, antigravity, provider_order suites pass.
`agy models` checked by hand here: lists ids tab-separated after a "Fetching..." line.

**Not verified**: the real copilot and codex endpoints (URLs and the Pi token fields `access`/`accountId` are
assumed; a wrong one just falls back to TIERS), real gemini with a key (none here), the pickers' look in the page.
