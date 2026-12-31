# B1346: the shared branch failed the gate

Before (on main, d3a369b18): every suite and gate failed within seconds of each other (run.log 23:57-23:58). A gate run
here failed even to start: `mkdir /tmp/b1346` -> "No space left on device"; `df -i /tmp` showed 1048576/1048576
inodes used (100%), while bytes were only 32% used. The listed failure lines (test_bug_evidence "ok" lines) were just
the tail of the output; that suite passes alone once /tmp has room.

Cause: test temp folders leaked into /tmp: ~27k `tmp*` (plan files, from processes killed before their atexit),
~12k `access-test-config-*` (tests/test_access.py made one per device with mkdtemp and never removed them),
~650 `ar-push-home-*` (tests/test_web_push_home.py, same), plus other projects' leaks.

Fix:
- Removed my own (user rycs) leaked folders in /tmp older than a day with the prefixes `tmp*`, `access-test-config-*`,
  `agent-runner-test-*`, `ar-push-home-*` (outside the worktree, on purpose: the gate cannot run otherwise).
  After: `df -i /tmp` 85% (158k free).
- test_access.py now makes its device folders under one root removed at exit; test_web_push_home.py removes its folder.
  After: both suites pass and the count of those folders in /tmp is unchanged before/after a run (5167 -> 5167).

Why B1250's check missed it: B1250 fixed a different failure (an audit test); nothing watches /tmp inode use, so
the leaks kept growing until it filled.

**Not verified**: the source of the remaining unnamed `tmp*` leaks (made outside a suite's TMP_ROOT) was not traced;
/tmp may fill again over weeks. Filed as a follow-up.
