# B1224 merge queue counts as activity; one 'being repaired'

Before (main), the check failing the way it was seen:
- `run_say('Running', 4, 0, 0, '', 3)` -> `('Stalled', 'warn')`: the snapshot passed only merging slots, never gates, so 6 gates running with 0 slots busy read as Stalled.
- three repair entries -> `['Being repaired', 'Being repaired', 'Being repaired']`.
- `tests/test_ui_model_mqueue.py` on main: fails (no `queue_busy`; words wrong; header 'finished, no slot busy' in 145-work.js).

Fix:
- `ui_model_mqueue.queue_busy`: gates running + the entry in a repair session; the snapshot adds it to the merging count given to `run_say`, so the pill says `0/4 working · 6 merging`, not Stalled.
- `merge_run`: `q.repairing` holds the task inside the repair worktree lock (repairs run one at a time); `state()` marks that entry `repairing`; rows say 'Being repaired' for it, 'Waits for a repair' for the rest.
- Work page header: 'Merge queue' (no 'finished, no slot busy').

After: tests/test_ui_model_mqueue.py and tests/test_ui_merge_queue.py pass.

**Not verified**: the live page with a real queue running (no gates running here to look at); covered by the model test.
