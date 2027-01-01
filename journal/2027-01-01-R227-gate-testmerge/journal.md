# R227 gate test-merge commits
Finding: kept_work() treats HEAD as unpushed unless a branch/remote contains it. A gate checks out a detached
test-merge (task tip merged into main), which is never on a ref. It is safe to drop when HEAD is a merge commit
and every parent is contained in a branch or remote (`git for-each-ref --contains <parent>`): the merge itself
is re-makeable, the work is on the parents. A non-merge detached HEAD stays kept.
Follow-up filed (code change, not allowed in research): waste_gates.kept_work accepts such merge HEADs; test in tests/test_waste_gates.py.
**Not verified**: dry run of old_gates on rycs (no access to rycs gate trees from this worktree); rule untested.
