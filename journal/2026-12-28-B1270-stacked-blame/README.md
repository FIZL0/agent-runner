# B1270 stacked gate failure blamed on the wrong entry

Why F856 missed it: F856's check was about done sending a task back to its session when main pushed a file over
its line cap; it never ran a queue stack where the entry behind fails because of the entry ahead, so the
blame order in `MergeQueue.failed` was never exercised.

Before (main's code): new checks in tests/test_merge_queue.py, with A bad and B good stacked on A, B's gate
ending first: `FAIL B1270: B failing on an untested A is not out` (B was evicted at once), and then
`AttributeError: 'MergeQueue' object has no attribute 'confirm'`.

Fix: `failed()` on a stack whose entries ahead have not all passed marks the entry `doubt` (keeps its place)
instead of evicting it. If an entry ahead fails, the restack makes it pending and it is tested again without
that entry. Once every entry ahead has passed, `confirm()` (called each tick by QueueRun._collect) evicts it
for repair. The run page shows a doubt entry as pending and "Waits for <entries ahead>".

After: test_merge_queue all ok (B is tested again on () and lands; A alone is repaired); test_merge_queue_run
and test_ui_model_mqueue pass.

**Not verified**: not run on a live iFizBox queue (needs that project's real gate); covered by the unit tests.
