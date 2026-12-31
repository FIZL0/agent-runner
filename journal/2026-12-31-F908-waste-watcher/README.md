# F908 waste watcher, part 1

Did: `agent_runner/waste.py` (look, Watcher, `agent-runner waste`), hooked into `Vitals.loop` (`look_waste`, every 60 s, Linux only),
`waste` command in cli.py, `tests/test_waste.py` with real detached processes (the test is their subreaper and counts as init).

Decisions:
- A page-only whose run is in a gate/repair folder is a leftover even though `reaper.persons()` says "the person's" for any runner argv; for those only tmux/a window protect. A run or Home (run/home argv) is always kept, any folder.
- "Live gate": any process of this user whose starter lives and whose command or working folder names the same gate/repair/test folder (full path).
- What `reaper.persons()` protects (and windows) is not listed at all, so the list holds nothing a person uses.
- Session rule ends only when Claude Code's registry was read in full; otherwise "report: in doubt".
- `[home] waste` is read from the device's ~/.config/agent-runner/runner.toml by waste.mode(), not added to config.py DEFAULTS (config.py not on this task's file list).
- The second-look memory is in Home's memory: a Home restart starts the 10 minutes again.

Tried/failed: test leftovers with a dead CLAUDE_CODE_SESSION_ID were killed by the run's own watch_temp (AGENT_RUNNER=1 inherited): the test strips it. Gate folder matched by fragment (`/gates/gate1/`) made a real gate on this machine look like the test's: now full paths.

Machine check: `./run waste` listed the repair page-only --handed and (on the first run) the gates/gate4 one, plus four stopped `sleep 1.5` in /tmp/agent-runner-test-* folders, and none of the person's apps. On later runs the gate4 one was left out because a gate was running in gates/gate4 then (never anything of a live gate).

**Not verified**: the Home loop ending things on this machine for real (Home not restarted from this branch); waste.jsonl seen only in the test.
