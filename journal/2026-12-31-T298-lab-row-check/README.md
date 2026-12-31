# T298: the check B1337 skipped (Tools with agent-lab listed)

- The live Runner Home (port 8770) runs the installed agent-runner (uv tool), not main, so it still serves the old page (its HTML still has `lab/here`). Restarting it was not mine to do.
- Instead: ran a second Home from this worktree (main's code, B1337 in) with a copy of the Home registry in /tmp/t298cfg (port 8799, tailscale off), `AGENT_RUNNER_HOME_CONFIG=/tmp/t298cfg python3 -m agent_runner home serve`, killed by its pid afterwards.
- The agent-runner project page via Home is proxied to its live run (old code), so I used agent-runner-demo (no run up: Home serves the page itself, worktree code). Its HTML has `labProject`, no `lab/here`.
- `run shot .../p/agent-runner-demo/?t=…#tools --wait '[data-k="lab"]'`: Tools > This machine shows the Lab row ("…in the agent-lab project.", Open). Screenshot: tools-lab-row.png.
- `--wait 'a[href*="p/agent-lab/"]'` passes: Open links to the agent-lab project's page through Home.
- Tried and failed: `--click '[data-k="lab"] a.btn'` finds nothing (the data-k attribute is not on an ancestor of the link as that selector assumed); the href check above replaced it.

**Not verified**: the live Home on 8770 itself, which shows this only after agent-runner is released and reinstalled there.
