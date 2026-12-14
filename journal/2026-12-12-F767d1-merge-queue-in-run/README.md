# F767d1: the run's merges go through merge_run.QueueRun

## What I did
- `merge.merge` now calls `merge_run.tries` when `[run] merge_queue` is on (the default): no MERGE turn, no
  `merge_tries`/`merge_batch`. A conflict is still fixed first by `fix_ahead` (outside any lock); then the task joins
  the branch's QueueRun (one per main checkout and branch, ticked by a driver thread) and its merge thread waits for
  the result. Gates run in `gate_pool` on the suites `test_map` picks (`run_gate_cmd`: the picked `tests/test_*.py`,
  else `[run] test` whole). Landing is `land.land` (under LANDING and freeze), then `record_landed`, auto release,
  push and release note, one landed task at a time under MERGE.
- A failed gate or land goes to `queue_repair`: a repair session (`repair_merge`) in a thread, in a kept
  `[run] home`/repair worktree; a committed repair moves task/<ID> and requeues it at the back; a FLAKE answer files
  the flake and requeues; no repair (off, or the session gave up) ends the entry and `_finish` parks it as wip/<ID>.
- QueueRun gained a lock, `results`, `requeue`/`give_up`, a `ref` (merge.fixed: a fix_ahead merge is what is gated
  and landed) and keeps the failed gate's whole output for the repair prompt.
- loop.py is unchanged: `Run.merge_in` -> `finish` -> `merge.merge` already reaches the queue; each finished task
  keeps its thread, which now only waits on the queue (park/tick bookkeeping in `_finish` stays as it was).
- The code sits in merge_run.py: merge.py has a 1500-line limit (test_runner checks it).
- tests/test_runner.py: its cases test the old path (batches, riders, holds), so it patches `merge_run.on` to
  read `[run] merge_queue` with default off. tests/test_merge.py passes as it is.
- tests/test_merge_queue_run.py: `t_run_drives_queue` builds a project, a `loop.Run` hands three finished tasks
  to the queue: two land and are recorded, the one failing its gate (repair_merges off) is parked as wip/.

## Tried and failed
- A `merge_queue = false` line in test_runner's make_repo toml: most of its cases build other projects, so that
  did not reach them; patched `merge_run.on` instead.
- The first run of the new test had two landed tasks' bookkeeping race (a FileNotFoundError in a merge thread):
  fixed by doing the recording under MERGE.

## Review (spec, one-shot)
- Fixed: the queue's default land step merged task/<ID> while gates used `ref` (merge.fixed): it uses `ref` now.
- Fixed: the requeue after a repair had no run-path test: `t_run_repair_requeues` (repair_merge faked to commit
  the fix) shows the repaired task goes back in the queue and lands last.
- Kept, with why: loop.py and the per-task finish thread stay (the thread only waits; parking and ticking live in
  `_finish`); `merge_tries`/`merge_batch` stay behind `merge_queue = false` for one release, as F767d said.
  `land.land` runs in queue order; `record_landed` runs right after, one at a time under MERGE, in the order the
  waiting threads wake (within half a second of landing), so the plan's bookkeeping may differ from the landing order.
  `landing` waits with no time limit: the repair thread always ends in `requeue` or `give_up` (it catches every
  exception), so it only blocks for as long as the repair session runs (`[run] fix_timeout` bounds that).

## Not verified
- A repair session in the queue path with a real agent: the run test fakes `repair_merge`.
- A live run on this repo with the queue on: not started here (it would merge into the real main checkout).
