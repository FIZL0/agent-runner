# B1200 merge health: a wait on the usage limits is not a stuck entry

- Before (main code): new check in tests/test_merge_health.py "B1200: an entry waiting on the usage limits is not waiting" FAILED on main: the entry held by `a merge-queue repair waits for the usage limits to reset` was listed as waiting over an hour.
- Fix: merge_health.stats notes that line; while no later event (a gate start, a landing, a repair, a run start/stop, a parked entry) shows the queue moving, `waiting` is empty. After: the check passes, and a second check shows the wait counts again once the queue moves.
- The limit line names no task, so the whole queue counts as held (one gate at a time behind the repair).

**Not verified**: none (log-parse unit test only; no live lumen log replayed).
