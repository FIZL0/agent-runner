# F902 bisect on red

Added merge_retry.bisect: tests both halves of a red batch (parallel when slots()>=2), recurses into each red half, finds every culprit; clash (both halves green) blames none; unbuildable half tried task by task. Tests in test_merge_retry.py.
Wiring into merge.blame (merge.py, outside this task files; needs a worktree per half for parallel) filed as F923.

**Not verified**
- Paseo merge behaviour (what R217 skipped): no network lookup made here either; the design follows GitHub merge queue / Zuul bisect as in docs/research/R-merge-batching.md.
- Live merge queue use: not wired yet (F923).
