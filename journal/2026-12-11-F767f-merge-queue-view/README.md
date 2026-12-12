# F767f: show the merge queue

- `QueueRun.state()` (merge_run.py) gives the queue in order (entries out for repair last, as `repair`), each running gate's start, and the pool size.
- `ui_model_queue.merge_queue_rows` / `merge_queue_lines` turn the run state's `merge_queue` into rows (Gate running N min, Passed, landing / waits for the one ahead, Being repaired, Waiting for a gate) and the status lines; the snapshot carries `merge_queue`.
- `status` prints the queue in place of `merging:`; the run page draws a "Merge queue" section ("5 in order · 2 of 3 gates running") in place of Finishing up when the queue has entries; with none it keeps Finishing up as before.
- tests/test_ui_merge_queue.py; `--fixture OUT` writes the lab snapshot with a 5-entry queue. Shots at 390 and 1280 dark (s390.png, s1280.png here): no overflow, rows read well.

Decision: the live loop does not yet write `QueueRun.state()` into the run state (F767d left QueueRun unwired in the loop; that wiring is in merge.py/loop.py, not this task's files). Until it does, the page keeps showing Finishing up.

**Not verified**: the queue on a live run, since nothing writes `merge_queue` to the run state yet (see above).
