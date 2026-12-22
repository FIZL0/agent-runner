# B1207 a merge waits for its after: task's work to be on main

Before (main): `merge_tries` (the old merge path, `[run] merge_queue` off) never looked at a task's `after:` field;
`git show main:agent_runner/merge.py | grep -c merge_after` prints 0, and the last check of
tests/test_merge_after.py ("merge_tries checks after: dependencies") fails on main's merge.py. The queue path was
already held by B1199 (merge_queue `held`), so the old path is where a ticked-but-unmerged dependency slipped by.
Obvious: the missing check is a line you can point to in merge_tries.

Fix: new agent_runner/merge_after.py `hold()`: while a dependency is not on the branch but its task/<dep> branch
exists, wait (poll 10 s, at most 4 h); a dependency with no branch, or a wait that ran out, leaves the merge alone with
a "held: …" reason. merge_tries calls it once before its tries. After: tests/test_merge_after.py passes.
sched.py not changed: the queue path (B1199) and this cover the merge itself.

**Not verified**: a live iFizBox run with merge_queue off; the full gate runs at the merge.
