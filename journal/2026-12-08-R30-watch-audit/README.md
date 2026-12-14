# R30: audit of the four scheduled-check modules

No code changed. Sizes: watch.py 1469 lines, watcher.py 369, loop_watch.py 256, until_watch.py 202.

## What each one is
- **watch.py** is not a scheduled-check module. It is a grab bag of run-health watching: transcripts, stalls, cut-offs and
  resumes, temp folders, memory, API and usage caps, upgrades, the idle Stop hook. Its name only collides. Nothing in it
  can become a watcher; it checks the run itself, and some parts (stop_hook, usage) are on hot paths and need no person's schedule.
  Finding: split it by area (usage, upgrade, memory/tmp, stop hook), a pure cleanup.
- **watcher.py** (K37): user-made watchers in watchers.json, due by `every` minutes, check then act (notify, queue a task,
  run a step). Own checks `ci:BRANCH` (red/green change) and `url:`; the rest go to `until.run`.
  It runs from loop.py's tick (`loop_tick`), on the scheduling thread, synchronously, with no lock on the main checkout.
- **loop_watch.py**: `watch_ci` (`[run] ci_watch`) and `watch_issues` (`[run] issues_watch`). Not a plain check: they hold
  MERGE, pull the external plan, require a clean TODO.md on the branch, file/reopen tasks with long forms, commit them,
  re-run failed jobs, answer issues when tasks land, handle approval gates. Heavy state: ci.seen files, issues.seen/filed/gates.
- **until_watch.py** (F427c): reads the until checks that blocked tasks wait on; runs each distinct check once per round
  (120 s) on its own thread; reopens a task when all its checks pass; raises Needs you items when a check cannot run for
  30 min or has not passed for 3 days.

## Can CI, issues and until checks be watchers?
- **Until checks: no, not as watchers, but they share the check call.** A watcher is a record that owns its schedule and acts.
  An until check is owned by a task line in TODO.md (`P.until_of`), deduplicated across tasks, with its own Needs you
  asks. Both already end in `until.run(check)`, so the real overlap is small: the cannot/stale bookkeeping and the round.
  Possible: a watcher with `then: 'reopen:<task>'` per task; this would lose dedupe and the Needs you asks, so not worth it.
  What can be shared: the thread+interval tick (`tick`/`_BUSY`/`_NEXT`) and `until.run` dispatch, which already is.
- **CI: partly.** watcher.py's `ci:` check duplicates what loop_watch does in miniature (latest conclusion changed), and is a
  third reader of `gh run list` besides `ci.py`. A watcher with `ci:` and `then: notify` is the cheap notification; `watch_ci`
  is a source of tasks with dedupe against open tasks, rerun of red jobs, test-owner matching. Making `watch_ci` a watcher
  would need a new `then` ("file red task") which is exactly `ci.file_red` + MERGE + commit. The shrink is small and the
  risk is high (the loop's MERGE rules). Recommend: keep `watch_ci`, make watcher's `ci:` read through `ci.py` (one gh reader).
- **Issues: no.** Needs gates, answers on landing, trust levels, the plan lock. It is a source (like sources_todo, sources_linear,
  sources_jira), not a check. It belongs with those, not with watchers.

## Real duplication found
1. Three copies of the preamble in watch_ci / watch_issues: MERGE acquire, plansync lock+pull, branch and clean-plan test,
   `ci.reachable`. Extract one context manager (`plan_window`) in loop_watch.py.
2. The "file a task and commit it, undo on a failed commit" block appears in watch_ci, file_issue and the gate code, and
   again in watcher.loop_tick (`queue`, B1033). Extract one `file_and_commit` helper.
3. `ci:` reader in watcher.py vs `ci.py`.
4. Interval ticks: CI_AT/ISSUES_AT, until_watch._NEXT, watcher's per-record `due`: three clocks.

## Proposed C tasks
See plan add lines filed with this commit (non-overlapping files).
## Not verified
Nothing was run; this is a read of the code. Behaviour of the proposed merges is untested.
