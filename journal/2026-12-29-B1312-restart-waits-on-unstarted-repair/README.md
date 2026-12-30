# B1312: a due restart waited on a merge whose repair had not started

## What happened (live 2026-12-29, run.log)
14:50:26 "R191: its gate failed; out of the queue for a repair" — then no "handing it to a repair session" line,
yet every "restart due for over 3600s; merges …" line until 15:36 named merge:R191 (that list is
`restart_holders`' output, so `stale_repairs` left R191 out).

## Cause
`stale_repairs` treated `q.repairing` as "a repair session runs". But `_queue_repair` sets `repairing` as soon as
its thread holds the repair worktree, before any session: during the fetch of the remote, the merge into the
worktree, `red_queue.check` of main, and the usage-limits wait. R191 sat in one of those steps, so it counted as
being repaired and held the restart.

## Why B1239's check missed it
B1239's test put the entry in `queue.evicted` with no repair thread at all (`repairing` empty), and then set
`repairing` by hand to stand for "a session runs". It never ran `_queue_repair`, so it never saw that the thread
sets `repairing` long before any session starts.

## Fix
New `merge_run.in_session(q, tid, run)` marks `q.in_session` only around the real sessions (the conflict
`refix` and each `repair_merge` call); `stale_repairs` reads `in_session`. `repairing` stays as it was for the
run page's "Being repaired" label.

## Checks
- Before the fix, new test `t_repair_not_started_does_not_hold_restart` (runs `_queue_repair` with a `_repair_in`
  that blocks before a session) FAILED on main's code:
  `FAIL no repair session started: stale` (want {'S2'}) and `FAIL its merge thread does not hold the restart`.
- After: tests/test_merge_run.py, test_merge_queue_run.py, test_loop_upgrade.py all pass.

## Not verified
The live run itself (needs a real gate failure with a due restart); covered by the test above.
