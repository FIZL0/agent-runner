# B1127: fence refuses a task's journal in the [plan] repo clone

## Reproduce
- The report's case (agent-lab F7, 2026-12-11) predates B1112 (landed 2026-12-12), which added `own_journal`.
  On main today the plain case passes: live agent-lab C3 wrote its journal to the plan clone on 2026-12-13, and
  the new test's direct and hook checks for the slot's own journal pass on main.
- What still fails on main: a combined session (F531). This session is on task/B1127 and also carries T101; the
  fence knows only the branch's task, so T101's journal folder is refused. Check on main (a detached worktree of
  main with tests/test_fence_journal.py, journal_tasks lines left out):
  `FAIL and a combined task's journal` (the hook denied plan/journal/2026-12-13-T3-b/journal.md for a slot on
  task/B7 whose brief says "## Combined tasks: T3, F4 (with B7)").

## Fix
- tools.journal_tasks: the task plus the tasks its slot's brief (notes/slot<N>.prompt) lists under
  "## Combined tasks: … (with <task>)", only when that task leads; fence takes a comma list.
- tests/test_fence_journal.py: [plan] repo layout with the clone beside the slots: own journal allowed, another
  task's refused, the plan's TODO.md refused; combined partner allowed; through the real `run fence` hook too.
- After: all checks pass.

## Not verified
- A live combined session in agent-lab writing a partner's journal: none was running; the hook test runs the same
  `run fence` command a slot runs.
