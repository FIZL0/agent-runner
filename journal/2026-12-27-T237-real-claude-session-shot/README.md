# T237: a real Claude Code session through the session shot harness

- `shoot()` takes `cmd` (run that in ttyd instead of the scripted sh) and `settle_ms` (time after the first draw).
- `claude_cmd()` runs the real `claude` with a one-word prompt in the repo folder, with the tests' scratch CLAUDE_CONFIG_DIR unset.
- `test_real_claude` in tests/test_web_session_shot.py, opt-in by SESSION_SHOT_CLAUDE=1 (it spends a Claude turn).

Tried and failed: a scratch folder stops on "Trust this folder?"; the tests' scratch CLAUDE_CONFIG_DIR shows onboarding (theme pick).
Result at 390 and 1280: connected, drawn, answer "ready" and the "· done" line stand well above the dock's chips (380 vs 655 px). Looked at the 390 shot: fine.
Seen: a "Reconnecting…" pill at the top in the shot, from the harness's stubbed EventSource, not the session.

**Not verified**: none (the gate skips the real-session test by default).
