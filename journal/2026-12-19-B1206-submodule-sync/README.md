# B1206 gate and repair worktrees sync submodules

Before (main's behaviour): tests/test_gitops.py test_submodule_bump builds a repo with a submodule, a gate
worktree, and a merge that bumps the submodule; after the plain merge (all main does before a gate) the check
"a plain merge leaves the submodule stale" shows the worktree's submodule still on the old commit — failing
on main the way partyboard N152/N153 saw it (gate built stale extern/aurora).
After: new gitops.sync_submodules (`git submodule update --init --force --recursive`) puts it on the new
commit; merge.merge_gate and merge.repair_merge call it first. Suite passes.

**Not verified**: a real partyboard merge (would need its next submodule bump); covered by the temp-repo test.
