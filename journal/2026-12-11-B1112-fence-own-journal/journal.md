# B1112 git fence: a slot may write its own task journal

- Reproduced: added cases to test_git_fence; before the fix the hook (subprocess) denied a Write to
  `<journal>/2026-12-11-T1-own/journal.md` with "outside your worktree" (captured output in the session).
- Fix: `tools.own_journal` + `fence(..., journal, task)`: an edit under `<journal>/<date>-<ID>-*/` or
  `<journal>/<ID>/` of the slot's own task is let through. The hook finds the journal from the project
  root's config (`cfg(ROOT).journal`, which follows an external plan) and the task from
  `AGENT_RUNNER_TASK` or the worktree's task/<ID> branch.
- harness.mjs needs no change: it calls `run fence`, the same Python rules.
- Another task's journal, a journal with no known task, and plan/TODO.md stay denied.
- Tried first: `cfg()` with no path in the hook read the process's own cwd config, not the project's; fixed with `cfg(argv[0])`.

**Not verified**: a live agent-lab slot with an external plan clone (only the unit + hook subprocess test ran).
