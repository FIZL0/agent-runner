# B1225: the shared branch fails the gate

- The CI red named in the brief (run 45466277726, `one line: Home's link` in test_home_service.py) was on 3a442f44c,
  before B765 (c80f474bd) fixed that expected ttyd line; main already has the fix, so that part needed nothing.
  B1072's check missed nothing on main: the CI run predates the fix.
- The local gate failure on main (.runner/merge-gate.log): tests/test_runner.py
  `FAIL a live session's and a non-runner process are left` (test_end_orphans).
- Cause: `watch_temp.end_orphans` reads the live sessions once, then scans /proc. Another gate's end_orphans
  (several gates run at once) that read the live set just before this test started its stand-in agent then
  sees `kept` in /proc and kills it. Same race in real runs for a session that starts during the scan.
- Before (main code): a new check in test_end_orphans with live_sessions stale on its first read:
  `FAIL a process of a session whose agent started just after the live read is left`.
- Fix: read the live sessions again after the scan, before ending anything. After: the same check `ok`.
- test_lazy_hints failure is B1226's, not touched here.

**Not verified**: the full gate is run by `done`; the race itself under real concurrent gates is not timed here
(the check forces the stale read instead).
