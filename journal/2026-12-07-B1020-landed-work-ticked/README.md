# B1020: a task whose work already landed is ticked, not blocked

Cause: with a plan kept outside the repo, `done` in a slot only leaves a tick mark (`<notes>/ticks/<ID>`) for the
merge to apply; when the session had nothing new to commit, the branch had no commits, `loop._finish` took the
"no commits" path, the merge never ran, so the mark was never applied, and after two such runs `no_commits` blocked
the task on a person.

Fix (agent_runner/no_commits.py): a no-commits run whose `done` left a tick mark is ticked at once on the next run
tick; and a task stuck after LIMIT runs whose own commits (subject starts with its id) are on the shared branch is
ticked instead of blocked. Nothing goes under Needs you.

Reproduced: new tests test_landed and test_done_mark in tests/test_no_commits_loop.py failed on main's code
(5 checks: blocked with DECIDE, not ticked, mark kept), and pass after.

done.py left unchanged: the fix where the mark is read covers it.

**Not verified**: not run against sa-local-runner's real plan (another project's run); the test uses an in-repo plan
plus a tick mark, which is the same code path except the plan publish.
