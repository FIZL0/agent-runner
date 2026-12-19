# B1180: the merge queue takes the remote's commits in

## Before (main's code)
tests/test_queue_upstream.py run against main's agent_runner/merge_run.py (the `upstream=` argument dropped,
as main's QueueRun has none) FAILS on main: "both land: their gates saw the remote commit", "main holds the
remote commit", "main pushes (a fast-forward)", "a conflicting remote commit sends it to a repair" all FAIL.
Run as is on main it fails with TypeError (no `upstream` argument).

## Fix
- QueueRun gets `upstream` (fetch, give the remote sha), `take_up` and `land_up` hooks.
- `_prepare`: after checking out the shared branch, when the remote has commits it lacks, takes them in
  (queue_for: renumber_upstream, merge_into, joined, refix: as batch_build) before the stack; the commit is
  kept per entry. A conflict raises: the entry goes to a repair.
- One fetch per 60 s serves every build started then (the test checks one fetch for two entries).
- `_do_land`: lands the kept branch+remote commit first (land.land), then the entry: the push is a fast-forward.
- `_repair_in` takes the remote in too, so the repair works on what the gate built.

## Why B1179's check missed it
B1179 tested merge.upstream() and the push wording; merge.upstream is only called from batch_build, the old
path. Its tests never ran with merge_queue on, so nothing showed the queue path never fetched.

## After
tests/test_queue_upstream.py: all checks pass; test_merge_queue_run and test_release_queue still pass.

## Not verified
- A real run on iFizBox with a pushed release: no such run here; the test uses a bare origin instead.
- A remote commit that conflicts with the task itself: the repair's merge conflicts and the task is redone
  fresh on the branch (conflict_redo), which still lacks the remote until a build takes it in; not run end to end.
