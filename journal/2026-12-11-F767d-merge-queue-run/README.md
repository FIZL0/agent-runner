# F767d: wire the merge queue into the run

## What I did
- `agent_runner/merge_run.py`: `QueueRun`, the driver: finished tasks enter `merge_queue`; each entry is built in
  a kept gate worktree (`gate_pool`) as main + the entries ahead + itself; its gate gets the suites `test_map.pick`
  picks; passed entries land in queue order; a failed one goes to `repair` and requeues at the back, and gates
  restacked behind it are cancelled. `on()` reads `[run] merge_queue` (default on); `restart_holds()` with
  `[run] restart_wait` (default 30 min).
- Holds removed when the queue is on (old path kept with `[run] merge_queue = false`):
  - `merge.merge_tries`: no `fix_ahead` wait, no `hold_for_release`, no `red_main.hold`, no release_first
    requeue; a conflict goes to a fix session in place (`inline`).
  - `red_main.check`: main's own failure still files the critical fix (first in line), but the task merges.
  - `loop_upgrade.hold_merge`: a due restart holds no merge until it has waited `restart_wait` with merges
    still under way (it restarts once none is).
- `tests/test_merge_queue_run.py`: 5 tasks in a temp repo land in order with 3 gates at once; a failing middle
  one is repaired and lands last; a red main's fix and a release hold nobody.

## Not done (partial)
The run's real merge thread (`loop.merge_in` -> `finish` -> `merge.merge_tries` / `merge_batch`) still gates one
batch at a time under the MERGE lock; it is not yet replaced by `QueueRun` with `land.land`, the repair sessions
and record_landed. That replacement is a large rewrite of merge.py; filed as a follow-up.

## Tried that failed
- First version kept the stack tuple in its wait list; after a land the queue shortens bases, so waiting entries
  were dropped for good. Now the wait list holds ids and reads the base when it starts.

## Not verified
- A real run with the queue on (no live run driven here): covered only by the existing suites and the temp-repo test.
