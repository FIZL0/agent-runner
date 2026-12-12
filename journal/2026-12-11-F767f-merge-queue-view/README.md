# F767f: show the merge queue

- `QueueRun.state()` (merge_run.py) gives the queue in order (entries out for repair last, as `repair`), each running gate's start, and the pool size.
- `ui_model_queue.merge_queue_rows` / `merge_queue_lines` turn the run state's `merge_queue` into rows (Gate running N min, Passed, landing / waits for the one ahead, Being repaired, Waiting for a gate) and the status lines; the snapshot carries `merge_queue`.
- `status` prints the queue in place of `merging:`; the run page draws a "Merge queue" section ("5 in order · 2 of 3 gates running") in place of Finishing up when the queue has entries; with none it keeps Finishing up as before.
- tests/test_ui_merge_queue.py; `--fixture OUT` writes the lab snapshot with a 5-entry queue. Shots at 390 and 1280 dark (s390.png, s1280.png here): no overflow, rows read well.

Decision: the live loop does not yet write `QueueRun.state()` into the run state (F767d left QueueRun unwired in the loop; that wiring is in merge.py/loop.py, not this task's files). Until it does, the page keeps showing Finishing up.

**Not verified**: the queue on a live run, since nothing writes `merge_queue` to the run state yet (see above).

## Second attempt (2026-12-12)

The first attempt was parked because the gate failed after merging on test_pitch.py (unrelated; B1115 fixes the gate on the shared branch). main had meanwhile wired the queue into the run (F767d1), so merge_run.py was redone on top of it: `QueueRun.started`/`state()` kept, plus `merge_run.run_state()` (all queues of this run), and loop.py writes it to STATE as `merge_queue`, so the live run now shows the queue. The page code is unchanged from the first attempt, so its shots (s390.png, s1280.png) stand.

**Not verified**: the queue on the live run page (needs the run restarted on this code, which stops merges in progress).

## Third attempt (2026-12-12)

Brought over from wip/F767f-2 by hand on current main (a plain checkout of merge_run.py and ui_model_snapshot.py would have undone B1115 and F787, so only the F767f additions were re-applied). test_control now passes (B1123). Passed here: test_ui_merge_queue, test_merge_queue, test_merge_queue_run, test_web_status_view, test_status, test_ui_model, test_control. Page code unchanged since the shots, so s390.png/s1280.png stand.

## Fourth attempt (2026-12-12)

wip/F767f-3 parked on a merge conflict in CHANGELOG/plan only; its code files checked out on current main (diff is additions only). Passed: test_ui_merge_queue, test_merge_queue, test_merge_queue_run, test_web_status_view, test_status, test_ui_model. Shots retaken from tools/lab.py with the 5-entry fixture at 390 and 1280 dark: no overflow.

**Not verified**: the queue on the live run page (needs the run restarted on this code, which stops merges in progress).
