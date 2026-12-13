# B1135: merge queue sends conflicts to a fix session, not to repair

Why F767f's check missed it: F767f's check was a UI test (tests/test_ui_merge_queue.py) and screenshots of the
queue drawn from a fixture; no check ran the run's queue with two tasks touching the same lines, so the
conflict -> repair path (merge_run._queue_repair) was never exercised.

Before (main's merge_run.py, new tests in tests/test_merge_queue_run.py): FAILED
- "the conflicting task went to a fix session", "and not to a repair session", "its fixed merge landed on main"
  — run.log: `Q2: not merged, parked as wip/Q2 — its gate failed: Automatic merge failed; fix conflicts ...; no repair: the repair session committed nothing` (the person's report, exactly)
- "the rewritten repair of Q2 landed" FAILED.

Fix (agent_runner/merge_run.py): QueueRun records conflicts (in the stack gate's prepare, and at land) in
`conflicted`; the repair thread sends those to `_queue_fix`: it waits for the entries ahead of it in its stack to
land or leave, then `merge.fix_ahead` (fix session: resolve, commit, kept as the fixed ref) and requeues. A
conflict with the branch found in the repair worktree also goes there. A repair whose why is "rewrote the merge"
is taken when the tree is clean and a new commit exists; the queue's gate then judges it.

After: all checks in tests/test_merge_queue_run.py pass.

**Not verified**: a real agent fix session in a live run (faked fix_merge in the test); merge.py unchanged.

## Second attempt (2026-12-13)
The first attempt (wip/B1135) was itself parked by this bug (its merge conflicted in plan/CHANGELOG and went to
repair). Its code diff applied cleanly to main. Re-ran before/after: on main's merge_run.py the suite has
FAILED checks ("the rewritten repair of Q2 landed", the conflict ones); with the fix, one check still failed
by queue order (Q2 queued before Q1, so Q1 was the one that conflicted): the check now accepts whichever of
the two same-line tasks is second. After: all checks passed.

## Third attempt (2026-12-13): the root cause, the join
Started from main with wip/B1135-2's merge_run.py and test diff (applied clean). Missing from it: the queue's stack
(QueueRun._prepare) and its default land (_merge_in) used a raw `git merge`, so CHANGELOG.md lines every task
adds conflicted on nearly every stack. Now both go through `join_merge`: join.renumber_doubles, join.merge_into,
join.joined (as merge._build_ahead does); the stack then gets carry_notes + plan archive (`tidy_plan`).
Only a conflict the join cannot do is marked `conflicted` and goes to a fix session.
`[run] merge_queue` added to config.py's defaults (true) so it is a known setting; false keeps the old path (merge_run.on).

New check t_run_record_files_joined: 3 tasks each add a CHANGELOG line and tick their task.
Before (main's merge_run.py): FAILED "no fix or repair session ran", "all three CHANGELOG lines landed",
"all three tasks landed" (log: `Q1: not merged, parked as wip/Q1 — its gate failed: Automatic merge failed; ...`),
plus the 4 conflict/rewrite checks of attempt 2. After: all checks passed. tests/test_config.py passes.

Note: the run's real land step (queue_land -> land.land) already joined; it was the stack's gate that broke.
The run lands via land.land on the fixed ref, not the gate's built commit; left as is (land.land joins too).

**Not verified**: a live run with real agent fix/repair sessions (faked in the tests).
