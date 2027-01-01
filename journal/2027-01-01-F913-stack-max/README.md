# F913: [run] stack_max

The queue already had a depth cap (B1330: max(2, pool size)). Added [run] stack_max (0 = gates_max, i.e. the pool size; min 2), read in QueueRun.stack_max() at start and before each gate start so a changed setting applies live. tests/test_stack_max.py: 6 queued, stack_max 3 -> 3 gated; red head fails only 2 behind.

Note: the 36-deep stack in the brief suggests the pool size was large there; stack_max lets it be capped below gates_max.

**Not verified**: a live run with a real red entry (only unit-tested).

Reopen (B1373 landed): the work is already on main; tests/test_stack_max.py passes again on it. Nothing new to change.
