# B1079: run status crashed on the Claude login line

Reproduced: a worktree of 274568a5^ (the main branch just before T49), `HOME=/tmp/b1079h run status` in
/tmp/t53/repo (the project T53 left, run stopped) crashed with
`AttributeError: 'NoneType' object has no attribute 'run'` in watch_usage.claude_login_line.
Cause: watch_usage did `from agent_runner.state import C` at import, before init() set it, and was not in
state.FAMILY, so share() never updated it.

Already fixed on main: T49 (274568a5) made claude_login_line read `state.C` at call time; T57 added
watch_usage to FAMILY. The same command with the current code prints the login line and no traceback.

Added: tests/test_status_cli_login.py runs `./run status` in a fresh project with an empty HOME and no
AGENT_RUNNER_*/CLAUDE* vars, and checks it ends 0 with no traceback and says the login line.
Tried: swapping only the old watch_usage.py into this tree does not make the test fail (T57's FAMILY entry
already shares C into it), so the before capture is the old worktree's output above, not this test.

**Not verified**: none.
