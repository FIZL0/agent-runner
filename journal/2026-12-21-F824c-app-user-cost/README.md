# F824c App user: cost of a pass

- New `agent_runner/app_user_cost.py`: caps (lower of `[app_user] tokens` and the run caps), `budget()` with audit.budget's
  shape (other tasks go on to audit.budget), STOP text (stop the app, land report with `Tokens:` line, put it in `--did`),
  CAP brief text (one agent, no subagents), and `spent()`/`history_line()` to read the line.
- Wired: slots.py budget check calls `app_user_cost.budget` (one line plus an import), outside the listed files but needed
  for the session to actually stop.
- tests/test_app_user_cost.py; test_slots passes.

**Not verified**: the CAP paragraph is not yet added to the pass's brief (that is brief_app_user.py, F824b's file), and
History shows the line only through `--did`; no live pass was run (no project here has an [app_user] block).
