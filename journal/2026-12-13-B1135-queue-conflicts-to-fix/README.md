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

## Third attempt (2026-12-13): joins, as the brief asks
Started from main with wip/B1135-2's merge_run.py, test and journal. Added the record-per-line join:
`merge_run.build_merge` merges as the old path did (`join.merge_into` with the task list's merge driver, then
`join.joined` for joinable files such as CHANGELOG.md), used both when a gate builds a stack and at landing.
Landing first fast-forwards the branch to the commit the gate tested (as built), else merges with the join.
A task merged onto a branch it already contains gets a --no-ff merge commit (the queue keeps one per task).
`[run] merge_queue` is now a real setting (config.py default true; REFERENCE.md line).

Before (main's merge_run.py, new check t_run_records_joined: 3 tasks each adding a CHANGELOG line and ticking
its task): FAILED — run.log: `Q3: not merged, parked as wip/Q3 — its gate failed: Automatic merge failed; fix
conflicts ...; no repair: no`, Q2 the same (the person's report).
After: tests/test_merge_queue_run.py all checks passed; tests/test_config.py passed.

Not done from the brief: renumber_doubles/renumber_upstream, plan archive and carry_notes in the queue's
build (the task list's merge driver covers ticks; doubled ids and the archive are not handled in the queue).

**Not verified**: a real agent fix session in a live run (fix_merge faked in the test); renumbering of doubled
task ids in the queue (not built).
