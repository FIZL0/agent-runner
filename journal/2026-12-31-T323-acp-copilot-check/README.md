# T323: check the ACP session core on Copilot

- `copilot` CLI 1.0.129 is installed and logged in here.
- Ran `python3 -m agent_runner.acp --model copilot: --once` in a scratch git repo (/tmp/t323/repo) with a small docs brief (add a usage line to README.md and commit). Copilot over ACP read the file, patched it, and committed `D1 usage line`; the session printed DONE and exited 0.
- Failed try: `--model copilot:gpt-5-mini` -> `Model "gpt-5-mini" is not available` on this plan (a plan limit, not a bug); the default model worked.
- No code change needed.

**Not verified**
- The full path through the runner (a D task picked by a run with `[run] acp = true`, merged by the gate and published): starting a second runner on a demo project from inside a task slot would compete with the live run; the session core itself, which is what F890a built, was run end to end.
