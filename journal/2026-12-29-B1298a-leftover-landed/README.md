# B1298a: no leftover question for work in the merge queue or landed

Reproduced (on main, via a detached worktree of main with the new test file): `tests/test_leftover_retry.py`
FAILED 12 checks on main: "no question while it is in the merge queue", "the question is gone",
"no question" (R5) and others — main asked under Needs you about a task whose work was queued or had landed,
as in iFizBox B803a's run.log (finished; in the merge queue → LEFT FOR A HUMAN → landed on main).
With the fix: all checks passed.

What changed (agent_runner/leftover_retry.py):
- tick/_block skip a task whose tick waits in the merge queue (`<notes>/ticks/<ID>`) or whose commit is on main.
- after asking, the record stays as `asked`; when the task's work lands, tick settles it: ticks the task
  (clears the question) and clears the pending tick.
- saved leftover/wip branches with files differing from main become a follow-up task naming the branch.
- `retrying()` ignores an asked record (so no_commits still counts).
- Test fixture: the plan commit 'R2' renamed 'plan R2' (a subject starting with the id reads as landed work).

Tried: a `git worktree add main` failed (main is checked out); used `--detach`.

**Not verified**: the live iFizBox run path end to end (loop → merge → tick ordering) — covered only by the unit
tests here, since reproducing it needs a real run with a session leaving work three times.
