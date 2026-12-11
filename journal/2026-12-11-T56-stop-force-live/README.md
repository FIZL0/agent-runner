# T56: stop --force against a live run with a running task

Ran the check B1070 skipped with tests/test_stop_now.py (real run processes, a fake agent on T2, a slow merge gate).
- test_long_gate: now asserts stop --force says "T2 stays queued ... plan cancel T2 --yes holds it": passes.
- test_hung failed on the branch as found: it expected output to end with "run stopped", stale since B1070 added the cut line.
  Once fixed, it failed again at random: the cut line was missing when the run hung before writing STATE's running list.
  Fix: stop_now._running_now falls back to slots whose slotN.live session is alive, by their task/ branch.
- Whole suite passed three times in a row after.

**Not verified**: Windows (the live-run tests do not run there).
