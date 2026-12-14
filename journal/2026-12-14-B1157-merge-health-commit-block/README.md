# B1157: merge health commits its own BLOCKED mark

- Added test `committed` in tests/test_merge_health.py: runs the real `file_item` (real plan add, real plan.block) in a temp git repo and asserts `git status -- plan` is clean.
- Before the fix (main's code) it failed: `got ' M plan/TODO.md\n?? .runner/\n' want ''` — the block's rewrite of TODO.md left uncommitted, as in sunbird.
- Fix: `file_item`, when using the real `plan.block`, then calls `plan._commit` on TODO.md/DONE.md (the same helper plan add's CLI path uses; it skips worktrees, merges and rebases in progress).
- After: suite passes ("all checks passed").
- Other runner-side plan.block callers were not audited in this task.

**Not verified**: none beyond the above (no live sunbird run).
