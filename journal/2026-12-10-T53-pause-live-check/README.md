# T53: live check of B1054 (pause never freezes the agent that ran it)

Ran a real `./run run 2` (this worktree's code) on a throwaway project in /tmp/t53/repo, with
`[run] agent` set to a shell script standing in for Claude Code, and the session's AGENT_RUNNER_* vars and HOME
cleared so it was a run of its own. Two tasks, F1 and F2. The agent in slot 1 ran `run pause` itself and then
kept writing a tick a second; the agent in slot 2 just ticked.

Result: passed.
- run log: `paused: everything held; the agents are stopped where they are`.
- 30 s on: slot 1's agent (the one that paused) at tick 32, state S (running); slot 2's agent at tick 0, state T (stopped).
- `run pause --off`: log `go on: the agents carry on where they were`; 6 s later slot 2's agent at tick 6, state S.

Then killed the run and both agents' process groups by the pids I had.

Tried first: the plan was added but not committed, so the first run started nothing (`F2's line is not in its
worktree's plan`); committed it and ran again.

Found on the way, filed as B1079: `run status` in that project after the run stopped crashed with
`AttributeError: 'NoneType' object has no attribute 'run'` (cli.py, claude_login).

No code change: the existing unit test (tests/test_pause_hold.py test_keeper) already covers this; the live run
confirms it holds end to end.

**Not verified**: with real Claude Code as the agent (its Bash tool runs commands in a session of their own; the
stand-in script ran `run pause` as a direct child). The ancestor walk in `pause_hold.caller` covers both, and
test_keeper puts the pause in a new session. The tailscale serve entry for port 8773 -> 8772 may have been added
by this run; it was left as is (one of many such entries already there).
