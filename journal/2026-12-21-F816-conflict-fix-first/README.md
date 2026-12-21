# F816: a merge-queue repair gives a conflict to a fix session first

Split: this part is _repair_in's own conflict; the retry when main moves is F816a (sched.py).

Did: in merge_run._repair_in the task's merge now uses M.merge_into; conflicted files are joined or go to
M.refix (fix session); a committed fix sets task/<ID> to the merge and requeues. Only when that fails does
merge_fixable.conflict_redo start the task fresh (its why says the fix session failed), and only a second
conflict asks the person (as before). _prepare is unchanged: its raise sends the entry to this repair.

Tests: two in tests/test_merge_queue_run.py call _repair_in on a repo where main and task/Q2 both change a file.
A first try through a whole loop.Run did not reach _repair_in: conflicts with main are fixed ahead of the queue.

Slip: early commands ran in the main checkout by mistake (cd to the repo path); the test file edit was copied
into the worktree and that one path restored in the main checkout, which is clean again.

**Not verified**: a real fix session (claude) on a queue conflict; faked in the tests.
