# F890g ACP by default

- `[run] acp` defaults to true: every non-claude role (copilot, codex, antigravity, ollama, [models.providers]) runs on its ACP agent.
- REFERENCE.md and SETUP.md say so; the harness loop stays as `acp = false` and for old transcripts.
- tests/test_control_harness.py pins `acp = false` (it tests the harness chat).
- Removing harness.mjs and control_harness.py is split out as C125: login.py (provider logins), fallback.py and control chats still use it, too big to remove safely in this run.

**Not verified**: live D tasks on copilot/codex/antigravity/ollama end to end (push denied, tell, resume) — needs those logins/agents in a live run; not attempted here.
- Gate: test_harness, test_no_claude, test_provider_login pinned to acp = false (they test the harness/old login path). test_web_toolpage and test_windows_posix_scan failed once under load, passed alone.
- done refused twice: test_since fails tests/test_no_claude.py, reproduced by running test_nightly_full_loop first (passes alone, also with my change). Filed B1384 (critical); blocked --after B1384.
