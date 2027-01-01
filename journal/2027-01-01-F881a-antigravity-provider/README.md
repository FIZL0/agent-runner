# F881a: [models] provider = 'antigravity'

Did: config accepts CLI_PROVIDERS ('antigravity') in model_provider, parse_model, model_tiers and task_model;
TIERS gains antigravity's (same as antigravity.TIERS, tested equal); new `cli_command(model, prompt)` turns a
settled 'antigravity:<id>' into `agy -p ...` via antigravity.command. Settings label 'Antigravity'.
harness_model stays false for antigravity (it runs as its own CLI, or over ACP via acp_agy).

Tests: test_antigravity, test_config, test_settings pass.

**Not verified**: the run loop picking cli_command when starting a session is not wired here (the task's files
are config/setting_words only; ACP path in acp.py already handles antigravity models). No real agy run.
