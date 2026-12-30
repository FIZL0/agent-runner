# B1302 a due restart held by a stuck merge never happened

- Before (main's code): new test in tests/test_loop_upgrade.py with CODE held, a merge thread that never ends, restart_stuck true, and the real restart_if_upgraded (restart_run mocked): `FAIL B1302: stuck merge, code held: restart_run called once` and `FAIL B1302: the restarting-anyway line is logged once`.
- B1266's test mocked restart_if_upgraded itself, so it never saw that the real one does nothing when only CODE is held.
- Fix: the stuck path sets RESTART[0], so restart_if_upgraded restarts; the line is logged once per due restart (keyed on restart_since).
- After: all checks pass.

**Not verified**: a real run's exec restart under a stuck merge (the test mocks restart_run; exec would replace the test process).
