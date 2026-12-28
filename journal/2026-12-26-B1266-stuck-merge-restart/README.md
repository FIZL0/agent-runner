# B1266 stuck merge holds the upgrade restart

- B1262 already let auto_upgrade itself go ahead past restart_wait; but the restart onto the new code
  (`restart_if_upgraded`) still waited for every live merge thread, so a merge that never ends kept the old version.
- Before (main code): new check in tests/test_loop_upgrade.py
  `FAIL a stuck merge no longer holds the restart past twice restart_wait`.
- Fix: loop_upgrade.restart_stuck: after 2x restart_wait since the restart fell due (held merges go in at 1x),
  live merges no longer hold it; logged. Restarted run merges finished branches as any restart.
- After: same check `ok`. Test put in test_loop_upgrade.py (the area's suite), not test_loop.py.

**Not verified**: a live run with a truly stuck merge (agent-lab) — not reproducible here safely; unit test only.
