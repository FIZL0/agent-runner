# B1371: no repair session for a merge held by the main checkout's edits

Before (main): repair() with a gate log starting "uncommitted edits in the main checkout ..." started
2 repair sessions and returned "the repair session committed nothing" (printed `sessions: 2`).
New test in tests/test_merge_retry.py failed on main (TypeError, and the variant above shows the sessions).

Fix: merge_retry.repair checks held_by_edits(out) first: logs, waits (wait_edits: polls state.edited()
every EDITS_POLL, at most LAND_WAIT, as land does) and returns RERUN_WHY, so the caller requeues the merge.
After: test passes, 0 sessions.

**Not verified**: a live run with real edits in the main checkout (would disturb the person's checkout).
