# T341: real parallel blame on a live red batch

Ran F923's skipped check as a test in tests/test_merge_blame.py (`live_red_batch`): a throwaway repo, six
real task branches (T1 and T4 add a file the retest fails on), a real `retest` command, and the real
`merge.blame` with the merge worktree plus `blame2` and two free gate slots.

Result: both culprits named (T1, T4); retests ran in both worktrees, in overlapping pairs (5 rounds of 2);
both worktrees left clean, detached at the base. No bug found, no code change in merge.py.

**Not verified**: a red batch in the live run of a real project (needs one to go red by chance); the
test is the same code path with real git and a real retest process.
