# F813 repair a failed gate until it passes

Did:
- New `agent_runner/merge_retry.py`: `repair` runs the repair session again when one ends without a usable fix
  (committed nothing, rewrote the merge, left edits uncommitted): the repair worktree goes back to the merge, and
  the gate log gets the last session's why, so the next one fixes on top. Bounded at 4 sessions per failure.
- `merge_run._repair_in` calls it instead of a single `repair_merge`. A committed fix already went back to the
  queue for a fresh gate (and a new repair on a new failure); a first conflict already redoes fresh (B1126).
- tests/test_merge_retry.py: rewrite, then nothing, then a fix ends repaired from the same merge each time;
  a why no session can change is not retried; bounded.
- Files: gate_pool.py/runner.py were named but the repair step lives in merge_run.py; a new module keeps it local.

Tried and left: making it unbounded ("never park") — a session that can never fix it would burn sessions for ever.

**Not verified**: a whole run where a real task's gate fails and conflicts the changelog and ends merged
(the test drives the retry loop with a fake repair session in a real git repo, not a full run with an agent);
the old merge path (`merge_queue = false`, merge.py) was not changed.
