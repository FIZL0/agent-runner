# B1335: red queue retries an entry when the fix landed before its check

Before (main's code): tests/test_red_queue_moved.py fails: `check()` takes no gate base, and on the moved,
now-green tip it returns '' so `_repair_in` goes on to give_up (parked):
`TypeError: check() got an unexpected keyword argument 'base'` (and without base: '' = parked path).

Fix: `red_queue.check(..., base=)` gets the gate's base (`q.bases[tid]`, passed from merge_run's `_repair_in`).
When the shared branch passes now but has moved since `base`, the failing tests are rerun on `base` alone; if
they fail there it returns `RETRY`, which `wait_fix` passes through at once, so the entry is requeued.
Decision: rerun on the base rather than trust it blindly, so a task's own failure is not retried for ever.

After: tests/test_red_queue_moved.py passes (RETRY on a moved fixed tip, '' on an unmoved green tip);
tests/test_red_queue.py passes.

**Not verified**: the original flake gate logs T283 skipped: the runner does not keep them, nothing to read.
