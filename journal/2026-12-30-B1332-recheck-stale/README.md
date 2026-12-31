# B1332: re-check a task on the new main when main moved far while it waited

Did: new module `agent_runner/merge_recheck.py`. `merge.merge` calls `merge_recheck.stale` before either merge path
(the batch turn and the merge queue), so a task never joins a merge stack in either. When main has more than
`BEHIND` (20) commits the task branch lacks, it builds the merge of task/<ID> with main (git merge-tree, no worktree
touched) and runs done_premerge's quick checks (`test_since` / `affected_tests`) on it in a scratch worktree.
A failure is returned as the task's why ("fails on the latest main it waited for: …"), so it goes back to its
session and never into the stack; a conflict is left to fix_ahead; a pass is remembered per (task tip, main tip).

Decisions: N is a module constant (20), not a new setting, to keep this task in its own files; merge.py stayed at
1500 lines by tightening the merge() docstring.

Reproduced (yes): `tests/test_merge.py` test_stale_recheck, run before the hook in merge.py was added (main's code):
`3 FAILED: a task failing on the new main never joins a merge / its why goes back to its session / and joins it`
(B1 went into merge_tries). After the fix: all checks passed.

**Not verified**: a live run where a real task waits behind 20+ commits; the test drives `merge.merge` with
`merge_tries` stubbed.
