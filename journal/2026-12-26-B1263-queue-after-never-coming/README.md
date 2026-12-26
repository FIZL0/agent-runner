# B1263: a queued task lost behind an after: that can never arrive

**Cause.** agent-lab T39 has `after: T27`; T27 was ticked with no commits of its own (its session changed nothing), and has
no task branch. The merge queue (B1199) holds an entry while its after: task is neither landed, ahead in the queue,
nor has a commit whose subject starts with its id on main. T27 never will, so T39 stayed `pending` for ever: state
file showed `{"id": "T39", "state": "pending", "since": null}` hours later, and `land()` skips held entries, so T37,
T38, B20, B21 landed past it with no line about T39. Same for agent-runner T169 (R147 note): `after: B1135`, and
`git log main --grep=^B1135` is empty and task/B1135 does not exist.

**Why T169's check missed it.** T169 checked that repairs land in a live run; nothing in it had an after: on a task
that landed without its own commit, and the queue gave no log line while holding, so the loss was silent.

**Fix.** `QueueRun._on_main` (merge_run.py): an after: task with no task branch and not in the queue (entries,
evicted, stack-held) counts as there, and the log says so ("has no task branch and is not in the merge queue; the
tasks after it do not wait for it"). The brief named merge.py, but the hold lives in merge_run.py.

**Check.** New `t_after_with_no_commits_does_not_hold` in tests/test_merge_queue_run.py: H2 (after: H2a, which has
no branch and no commit) queued, then H3 queued.
- On main's code (before the fix): FAILED "the queue emptied", "both landed, the one queued first too", "the log says why it did not wait" (/tmp/b1263-before.txt).
- After the fix: all checks passed.

One after-run had a failure in the unrelated t_repair_says_mains_own_holds (M2 parked instead of held); it passed on
the rerun; filed as B1264.

**Not verified:** the live agent-lab run still holds T39 in its in-memory queue on 0.143.3; it lands once the run
runs this code (restart/upgrade). Not done here: restarting another project's run is not this task's.
