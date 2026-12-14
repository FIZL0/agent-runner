# B1153: Retry on a task parked twice did not restart it

Reproduced: new check in tests/test_tried_why.py (wip/T1 and wip/T1-2 made, then `plan retry T1`)
FAILED on main's code: "after Retry the earlier parks are forgiven: got ['wip/T1', 'wip/T1-2'] want []",
so sched.pick would block it on a person at once (PARK_LIMIT=2).
Fix: tried_why.forgive_parks notes the current parked attempts in parked-seen.json (as sched.forgive_park does);
plan retry calls it, so the Retry is the person's go-ahead and the task gets PARK_LIMIT more attempts.
Tried first: calling sched.forgive_park from plan; failed because a plan command has no run state (sched.C is None),
so forgive_parks reads the branches and file through the plan's config.
After: suite passes. Touches plan.py (_p_retry, two lines) besides the listed files: that is where Retry runs.

**Not verified**: a live run picking the retried task (the test checks parked_attempts, which pick uses).
