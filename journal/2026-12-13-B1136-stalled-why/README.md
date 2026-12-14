# B1136: a stalled run says why, and Retry them

## What I did
- Reproduced on main's code: `tests/test_ui_stalled.py` builds an up run with 2 idle slots, no merges, and every
  ready task (F1, T7) in STATE's `tried`. On main the pill says Stalled but the snapshot carries no reason and there
  is no control to retry: `before.txt` (exit 1; FAIL "the tried ready tasks named", "the reason in words",
  "with the control that retries them", "retry_tried is a run control").
- Fix: `agent_runner/retry_tried.py` (new area): `stalled_why()` names the tried ready tasks in plain words;
  `agent-runner retry` (cli `retry`) leaves a mark in the notes that the run's tick (`loop_after.after`) reads,
  emptying its tried set so the next pick may start them again. `ui_model_queue.stalled_why` puts it in the snapshot
  (`stalled`) only when the pill says Stalled; a run control `retry_tried` ("Retry them") runs `retry`.
- Page: `stalledHTML()` in 076-status.js, drawn first on Running now and on Work (145-work.js: Stalled opens Work).
  Rule written in docs/style/parts.md.
- After: the same test passes; screenshots of the fixture run page at 390 and 1280 (after-*.png Running now,
  work-*.png Work), no sideways overflow. `serve_fixture.py` serves that fixture.
- test_ui_model_controls' full list of controls gained retry_tried.

- Note on before.txt: its first test ran the snapshot on main's code (only the new test file was there; the module
  draft was not yet wired in), so its four FAILs are main's behaviour; the ImportError at its end is the third test
  importing the unfinished new module.
- Review: other stall reasons still show no card: filed B1137.

## Decisions
- The reason covers any task tried this run (merge-conflict park or ended still open): STATE only keeps the tried
  set, not why; the words say both.
- Retry retries every tried task, not just the shown ones: the run's tried set is all the run keeps.

## Not verified
- A real live run pressing Retry them end to end (the tick is tested with the mark; a live run with tried tasks
  was not set up here, it would need real task sessions failing to merge).
