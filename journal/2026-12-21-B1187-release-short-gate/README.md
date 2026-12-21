# B1187: a release's bump gets the short gate in the merge queue

The task said V86 was batched with F823c. The run log says otherwise: V86 entered the merge queue alone
("1 of 1", 05:32), F823c's gate ran on its own and failed at 05:47, and V86 landed at 05:51. The merge queue
(merge_run, F767d) has no batches. The real cause: `QueueRun._cmd` forced the whole gate on every release
(F767e), so B1099's no-suite pick for a version+CHANGELOG diff (tools/test_since.py) never ran in the queue.
T87 read the 18 minutes as batching.

Reproduced: the new check `t_bump_only_release_runs_no_suite` in tests/test_release_queue.py FAILED on main's
code ("and the whole gate is not asked for": `_cmd` asked for the full gate for a bump-only release).
After the fix it passes.

Fix: `merge_run.bump_only` (only CHANGELOG/plan/journal/release-notes files and `__version__` lines changed);
`_cmd` then gives the gate `true` for such a release. A release that changes anything else still runs the full
gate (F767e kept, check updated so its release changes a file).

Files: the fix is in merge_run.py and test_release_queue.py, not the merge.py/test_merge.py the task listed:
merge.py's batch path already merges releases alone, and the queue is what runs now.

**Not verified**: the next real release's gate time (needs a real release in the run).
