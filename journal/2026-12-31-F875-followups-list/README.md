# F875: Follow-ups list on Plan

- `ui_model_followups.py`: rows of the open `(follow-up, low)` tasks when `[run] followups = "ask"` (same filter as `sched.followups_held`), read from the main checkout's TODO.md; in the snapshot as `followups` (one line in web_snapshot.py).
- `web_followups.py`: actions `followup_start` (`plan edit ID --pri normal`) and `followups_start` (each id); Drop is the shared `drop` action.
- Page: `078-plan-followups.{js,css}`, a section "Follow-ups · N" in Work's right-hand rail (145-work.js), folded by default (not in WORK_OPEN). No Needs you items.
- tests/test_web_work.py: its source-string check of WORK_RAIL/WORK_ELSEWHERE updated for the new key.
- Checks: tests/test_web_followups.py (rows, actions, headless Chromium page: collapsed, Start, Start all, Drop), test_web_work, test_web_scheduled, test_web_shared pass.

**Not verified**: the list on a real run with followups = "ask" set (this machine's runner config not changed); the headless test covers the drawing.

## Review
- "filter not checking follow-up": P.PRI_TAG is `\(follow-up, LEVEL\)`, so it does; kept a copy of the filter on the main checkout's lines since `sched.followups_held` reads a branch's plan text.
- F872's skipped check (the list on the Plan page) is now the headless page test in tests/test_web_followups.py.
- Start all with a partial failure: the rows that did move go at the next snapshot (a few seconds); left as is.
