# T302: tests/test_merge_queue_run.py flake

What: the gate failures on 2026-12-25/26 (repair sessions for F855, B1248a) all failed the same four checks of
`t_repair_says_mains_own_holds`: M2 was parked instead of held for a critical fix. The fake repair said
`MAIN: check.py`, but `red_queue.file_fix` (holding LANDING) found plan/TODO.md dirty and filed nothing: at that
moment M1/M3, which land "as part" (their branches leave their plan line open), were having their rest filed by
`part_landed.after_part`, called from `land.record_landed` under MERGE but not LANDING. The run.log in each
failure shows "M1/M3: landed as part ... filed M1a" in the same second as M2's park.

Fix (test only, per the task's files): the test wraps `part_landed.after_part` to take `state.LANDING`, so the
part bookkeeping and the fix filing take turns. The product race is filed as B1347.

Tried: running the suite 6 at once before the fix did not reproduce the flake (all passed); after the fix 8 at
once all passed.

**Not verified**: that the flake is gone under the real merge-gate load; it never reproduced here, so the fix
rests on the failure logs' timing, not a seen failure turned green.
