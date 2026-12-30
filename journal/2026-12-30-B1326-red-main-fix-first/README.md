# B1326: a red main's fix is gated alone and lands first

Before (main's code): new test `t_red_main_fix_jumps_the_stack` in tests/test_merge_run.py FAILED on main:
the fix was gated on ('T2','T3','T4','T5'), not alone, and landed ['FIX'] only (all 5 others evicted).

Fix: `QueueRun.fix_first()` in merge_run.py, called whenever a gate fails. Every critical entry (urgent at add,
or critical in the plan now) behind entries not yet passed moves ahead of them, is gated on main plus only what
passed, and lands first; stacks behind it are rebuilt and their gates cancelled.

After: the same test passes (fix base (), landed first, the others land after it). test_merge_queue_run and
test_merge_queue pass too.

Decision: the trigger is any gate failure, not a proven "fails on main without the task" (that would need an
extra gate of bare main); moving a critical fix first is harmless when main was fine. Naming-the-test matching
was not done: critical is what the brief's examples were.

`plan move ID top` for a task waiting to merge: `fix_first([ID])` exists, wiring plan.move to the run's queue is
outside this task's files: filed F888.

**Not verified**: a live run with a red main (only the temp-repo test).
