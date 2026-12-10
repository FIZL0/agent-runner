# F735: outcome items that need no decision stop reaching Needs you

What I did
- New `agent_runner/outcome_triage.py`: `settle` takes what the runner can handle out of a landed task's outcome:
  skipped runner checks → queued as low-priority check (T) tasks after the task; a partial/not-possible's next idea
  → queued as the next try (or a filed follow-up just linked); a bug never reproduced → one plain line on the
  'Try these by hand' list. `settle_hand` queues by-hand checks that name a machine tool (headless, screenshot,
  ttyd, test…, and no phone/device/person word) and leaves the rest in plain words (no ids, hashes, backticks).
- `outcome.asks` runs `settle_backlog` once per outcome file (marked `settled`), so the existing backlog in every
  project is cleared on upgrade the same way; items left with nothing for a person close into outcome-history.
- What still reaches a person: a leftover, a not-possible with nothing to try next, a check that could not be queued,
  and real by-hand steps.
- The by-hand card's lines drop the task id.

Tried that failed
- First version let `plan add` run in-process on whatever config: test_task_outcome then added two tasks to this
  worktree's real plan/TODO.md. Reverted those lines; `_add` now only queues when `c is state.C` (the runner's own
  project; another project's backlog is queued by its own runner), and tests swap `_plan_add`.

Decisions
- A fixed task with only --next is not queued (F720 already shows it as a Landed line only).
- Not-possible with no next idea stays a card: that is a real decision.

**Not verified**
- The live Needs you list of this machine's projects after upgrade: not run here (it would queue real tasks into
  the main plan from a worktree session); covered by tests/test_outcome_triage.py on a temporary plan.
