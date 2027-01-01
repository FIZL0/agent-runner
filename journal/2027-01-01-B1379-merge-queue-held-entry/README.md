# B1379: a merge queue entry lost silently

What happened (agent-lab run.log, 2026-12-26): T39 joined the merge queue 1 of 1 at 10:08:29. Its plan line has
`after: T27`, and T27 was ticked on 2026-12-19 with no commits. The queue (merge_queue.MergeQueue) keeps an entry
whose after: task is not on main out of the stacks. T37, T38, B20 and B21 got gated and landed past it, and no
log line said so. The run was 0.143.3, which came before B1263 (the "no task branch and no queue place" fix, in
0.148.0). After the restart on 2027-01-01, the log says "T27: has no task branch ... do not wait for it", and
T39 landed. B1343 later made sure the entry at the head of the queue gets gated.

The entry was not dropped. It was held, silently. Two gaps were still there on main:
1. The dependency keeps a local `task/<id>` branch that has nothing of its own (it sits at or behind main). In
   that case `_never_coming` returned False, so the entry was held for ever and nothing was logged.
2. No line ever said that an entry waits on an after: task.

Fix (agent_runner/merge_run.py): a dependency branch that is an ancestor of the shared branch counts as never
coming, and the log says so. `add` now logs "waits for X to land first (after:)" when the entry is held.
Test: tests/test_merge_held.py. It is a new file, so it does not clash with test_merge_queue_run.py's report
line. The brief named merge.py, join.py and test_merge.py, but the queue's code is in merge_run.py, so neither
file was changed. The "F36 dropped from origin" line only cleans up the origin branch and does not touch the
queue.

Before, on main's code (before.txt): H7 (after: H7a, whose branch has no commits of its own) stayed in the queue,
and H8 landed past it. 4 FAILED: "the queue emptied", "both landed", "the log says why it did not wait", and
"one line says what it waits for". After (after.txt): all passed. test_merge_queue_run.py passes too.

**Not verified**: not watched on the live agent-lab run, which needs that run to be restarted on a release.
