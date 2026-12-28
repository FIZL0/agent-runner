# B1261 stack conflict requeue loop

Cause: `_repair_in` (merge_run.py; the code lives there, not merge.py/join.py) requeued every entry whose gate
said "conflicts with the stack" (B1196). Requeued at the back, it stacks on the same entries, clashes again: a loop.

Fix: QueueRun remembers the branch tip at each stack-conflict requeue (`stack_tips`). The same tip clashing again
goes to `hold_for_stack`: out of the queue (still listed as repair) until every unheld entry in the queue then has
left it (landed or out), freed in `tick` by `_free_stack_held`. A new commit on the branch requeues as before.

Check: new test t_stack_conflict_again_holds in tests/test_merge_queue_run.py.
- On main's merge_run.py: `FAIL requeued once, then held while the same commit clashes with the same stack` (requeued 3 times).
- With the fix: all checks passed.

**Not verified**: the live openscrap run (F30) under load; only the unit-level queue was exercised.
