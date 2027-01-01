# F923 merge.blame uses merge_retry.bisect

- New module agent_runner/merge_blame.py: blame() runs merge_retry.bisect over a pool of worktrees (the merge
  worktree plus a kept `blame2` when `gates_max >= 2` and memory is free), so both halves of a red batch are
  retested, at once when a slot is free, and every culprit is found (the old search stopped at the first).
- merge.blame is now a thin wrapper (merge.py got shorter, stays under its line cap); it takes `branch` to build blame2.
- tests/test_merge.py: two blame stubs take the new optional argument.
- Tests: test_merge_blame.py (new) and test_merge.py pass.

**Not verified**: a real parallel blame on a live batch (two worktrees, real retest hook); only stubbed.
"Free gate slots" is read as gates_max>=2 and memory_ok, not live gate occupancy.
Paseo merge behaviour lookup (skipped by F902): not done, no network lookup; the design follows docs/research/R-merge-batching.md.

- test_runner's E case (four tasks that each break t_x) expected only E1 blamed; now all four are: test updated.
- done's pre-merge check fails on main's own red test_runner check (REFERENCE.md lacks `[run] stack_max`, from
  the open F913). Blocked --after F913.
