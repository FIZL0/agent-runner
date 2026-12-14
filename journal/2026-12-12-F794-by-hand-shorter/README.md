# B1142 + F794: one follow-up per skipped check; shorter by-hand list

B1142: `outcome.on_done` now sees a task whose title is a "Run the check(s) ..." follow-up; its skipped
runner checks go on the by-hand list instead of the outcome (so `outcome_triage.settle` files no further
Run the check task). Why B1016's check missed it: B1016 was dropped (replaced by F674) and its cases tested
one task's outcome, never a follow-up of a follow-up, so the chain T38->T28->T26->T24 was never exercised.
Test: tests/test_outcome_route.py test_check_follow_up_once.

F794: `by_hand` lists a check once even when several tasks asked it (compared case/punctuation-blind);
`keep_by_hand` files a low-priority T task for a check a configured [run.tools] entry names (unless it says
"tried"), instead of listing it; grouping by device was already there (F747, hand_groups). "Free" is left
to the filed task: it takes the shared tool's lock when it runs. Test: tests/test_outcome.py.

Note: both changes ended up in B1142's commit (done commits the worktree).

**Not verified**: not run against lumen's real 77-check list (no copy of its state here).
