# B1239: a stale 'Being repaired' entry held the restart for ever

Cause: `loop_upgrade.upgrade_tick` restarts only when `run.merging` is empty. A finished task's merge thread waits
in `merge_run.landing` until its queue entry has a result; an entry out for a repair keeps it waiting while its
repair thread waits for the repair worktree, for a fix task to land (`red_queue.wait_fix`: that fix's merge is
itself held for the restart, a deadlock), or after the repair thread ended. No gate or session runs, yet the
restart and every merge held for it wait.

Fix: `merge_run.stale_repairs()` (evicted entries that are not the one in a repair session) and
`restart_holders(merging)`; a due restart waits only for the merge threads not merely waiting on a stale repair.
The restarted run finds those tasks finished and not merged and merges them again (loop.py start-up `unmerged`).

Check: tests/test_merge_run.py, a queue with an evicted entry and no repair session, its merge thread alive,
changed code waiting.
- Before (main's code, the test without the new helpers' asserts): `FAIL the run restarts on the changed code` — the restart is held.
- After (this branch): all checks passed; and with a repair session running for it, the restart still waits.

**Not verified**: a live run with real stale repairs restarting and re-merging them end to end (needs a run in that state; the start-up re-merge of finished branches is existing behaviour, not changed here).
