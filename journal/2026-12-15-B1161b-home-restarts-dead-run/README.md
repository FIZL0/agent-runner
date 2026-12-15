# B1161b Home restarts a run that died without a stop

- Took the earlier session's work from wip/B1161b (home.py RunWatch + death_why + note_run_log; test in
  tests/test_home_runs.py). The wip branch's other files were stale main content, not brought over.
- Before (main): Home has no watch at all (`grep -c RunWatch` on main's home.py = 0); the new check
  `died_run_is_restarted` fails on main (AttributeError: no H.RunWatch) — nothing restarts a killed run.
- After: test kills a stand-in run holding the run lock; RunWatch.look() starts it again once with Home's start,
  run.log gets "the run died without a stop (Result: oom-kill)…"; a run with `run stopped` stays down.
- The earlier gate failure was in another suite (the wip line names a trust-entry check that passes here); rerun via done.

**Not verified**: the real systemd journal text for an oom-killed scope (death_why is stubbed in the test; no
safe way to OOM-kill a real run here); the live agent-runner-home.service restarting a real run.
