# F781 — tried-and-stopped tasks: why, next step, Retry (issue #13)

## Done
- `agent_runner/tried_why.py`: from the last end event in events.jsonl (parked, left, part landed, no commits) a
  tried task gets `why` (failing step + key line), `next` (recommended step, e.g. "retry from wip/B962 and fix the
  build"), and `log` (a log path the reason names).
- `plan retry ID [TEXT]`: notes the open task with `retry: last attempt stopped at …; next: …`; the line change puts
  it back in the same run's pool (`land.retry_reopened`) and the brief carries the note.
- Queue rows (`ui_model_queue.queue_rows`) carry `tried` for open tasks in STATE's tried; the row says
  "Stopped this run: …", opens to "Next: …" (+ log) and a Retry button (`queue_retry` control).
- `status` prints "tried this run, still open:" with why, next, and the `plan retry` command.
- tests/test_tried_why.py; two counts in test_ui_model_controls / test_web_plan updated for the new control.
- After the spec review: the step is the one named last in the reason (clippy repaired, then the build failed
  reads as build), words match at word starts (no 'test' in 'latest'); a blocked tried row (part landed, rest
  blocked) gets the info too, and `plan retry` of a blocked task unblocks it with the note.
- Kept as is: the log is shown as its path in code, not a link (the run page serves no notes files);
  `needs` is unchanged on purpose (a still-open failed task is not waiting on a person).

## Tried that failed
- First `plan retry` read events via `status.read_events()`, but a `plan` command has no run state loaded
  (state.C is None), so it saw no events: added `tried_why.read(c)` reading the config's events.jsonl.
- A separate `triedNote` JS helper broke test_web_plan's line-sliced page script; inlined into `planCard`.

## Not verified
- The end-to-end check in a demo project (a task failing its real gate in a live run, then pressing Retry on the
  run page): not run; it needs a whole live run with a failing gate. Covered instead by unit tests of the row,
  the control, the page's planWords (node), `plan retry` in a temp repo and `retry_reopened` taking it back.
- No screenshot of the row was taken.
- `needs` output is not changed (only `status`); a tried, still-open task is not a Needs you item.

## Second attempt (wip/F781 parked on a merge conflict)
- Merged wip/F781 onto main again; the conflicts were only in CHANGELOG/plan files, which `done` writes, so they
  were taken from main. Suites tried_why, ui_model_controls, web_plan, plan, ui_model_queue, status pass.
- Review: removed a repeated check in test_tried_why; `tried_rows` now reads the config's events.jsonl when
  `status.read_events()` gives nothing (a process with no run state loaded). Left as is: `needs` (not a person's
  item), log shown as a path (no notes route on the page), retry of a blocked task unblocks it (T123's part-done case).

## Third attempt
- wip/F781-2 failed the gate only on main's test_control wording check (fixed on main by B1123). Merged wip/F781-2
  onto main; CHANGELOG conflict taken from main. Suites control, tried_why, ui_model_controls, web_plan, plan,
  ui_model_queue, status pass.
- Review: status now falls back to events.jsonl (passes no events); session-quit step words narrowed (no bare session/exit); plan files restored to main so done ticks. Kept: needs unchanged, log as path, blocked retry unblocks (T123 case).

## Fourth attempt
- wip/F781-3 parked on a merge conflict (CHANGELOG). Merged it onto main again, CHANGELOG taken from main.
- Gate then failed test_runner: cmds.py at 1503 lines (limit 1500). Moved the status lines into
  `tried_why.status_block` and called it from the existing status hint loop: cmds.py stays at 1500.
- test_no_claude failed once in the full gate and passed alone (load flake, not touched here).

**Not verified**: the demo-project end-to-end check (make a task fail its gate, press Retry on the run page) was not
run live; covered by test_tried_why, test_web_plan and test_ui_model_controls.

## Fifth attempt (2026-12-13)
- Merged wip/F781-4 onto main. Conflicts: CHANGELOG.md (took main's; done writes the line) and
  tests/test_ui_model_controls.py (main's B1136 added `retry_tried`, "Retry them" for the stalled card; kept both
  it and this task's per-row `queue_retry`). Suites ui_model_controls, ui_model_queue, plan, tried_why, web_plan,
  cmds, status pass.
