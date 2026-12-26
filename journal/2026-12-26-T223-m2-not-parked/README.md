# T223: make `M2 not parked` robust

What it raced: in `t_repair_says_mains_own_holds`, M2's repair says the failure is main's own, and
`red_queue.file_fix` commits a critical fix on the plan in the main checkout. M1/M3 land on main at the
same time (land moves the checkout under LANDING), so `file_fix` could see plan/TODO.md as mid-edit or hit
git's index lock, return '', and M2 was parked instead of held. That is a real product race too.

Fix: `red_queue.file_fix` now holds `S.LANDING` (as settings_live does for its commits in the checkout).
Callers run in repair threads, never under LANDING, so no deadlock.

Checks: test_merge_queue_run.py and test_red_queue.py pass.

**Not verified**: the failure under load itself was not reproduced (only seen in a merge gate); the cause is
read from the code.
