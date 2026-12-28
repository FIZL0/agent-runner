# F856: try the work on the latest main before the merge queue

- New `agent_runner/done_premerge.py`: after `done`'s gate passes (not blocked, not docs-only), it commits the
  worktree as it is into a scratch commit (scratch index; the session's files and index untouched), merges it
  with the main tip via `git merge-tree --write-tree`, and, when main moved, runs `[run] test_since {base=main tip}`
  (else `[run] affected_tests` with the task's files) in a scratch detached worktree that is removed after.
  Conflict or failure: `done` exits 1 and tells the session to `git merge main` and fix. Nothing ticked.
- Each outcome is a line in `.runner/run.log` ("caught before the merge queue" / "tried on the latest main ...
  passed"); `done_premerge.counts()` counts those against "handing it to a repair session" for before/after.
- `AGENT_RUNNER_NO_PREMERGE=1` skips it.
- merge_run.py needed no change: the queue's repair path stays as it is for what still gets through.

Decision: no new setting (a new setting needs REFERENCE.md docs, F854's own failure); reuse test_since /
affected_tests. `test_since {base}` with base = the main tip is the same selection the merge queue's gate
(merge.gate_cmd) runs, so what fails there fails here first.

Decision: the merge is built on the side (merge-tree + scratch worktree), not into the task's branch: at
`done` time the worktree is usually uncommitted, and a merge into it could leave conflict markers in the
session's files. On a failure the session is told to `git merge main` itself and fix.

Review fixes: conflict file names read correctly (tested), a timeout or no scratch worktree is said and logged,
merge_health counts "caught at done" beside repairs (the before/after number on its page).

**Not verified**: the before/after repair numbers on the live run (only after it lands and runs a while);
the line-cap test of this repo lives in tests/test_runner.py, which test_since picks only when the task's
files are named there or are core files.
