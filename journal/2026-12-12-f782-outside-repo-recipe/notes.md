# F782 — edits outside the repo get a recipe in the setup doc (issue #15)

- New `[plan] setup_doc` (default `docs/SETUP.md`).
- `agent_runner/outside_repo.py`: the brief rule (added to every non-concept brief's Project policies) and
  `done --outside-repo "<what>"`'s refusal: the doc unchanged since the merge base (or in the working tree), or
  its added lines hold a home path, an IP, the username or hostname.
- Decision: the "done asks whether" is an opt-in flag, not a required answer: making it required would refuse
  every `done` in flight and every project's custom flow; the brief tells each task to pass it.
- docs/SETUP.md: new section "Edits outside the repo" with an example.
- tests/test_outside_repo.py; test_setting_checks VALUES gains the key.

**Not verified**: monitor names and tokens are not detected (no reliable pattern); left to the brief rule.

## Second attempt
- The first landing failed the gate on tests/test_control.py: that fails on main too (control brief ~9,600 chars
  past BRIEF_MAX 9,500), not this task; filed B1122 (critical).
- Dropped the old attempt's CHANGELOG/plan tick. Review fixes: the doc check is now one diff from the merge base to
  the working tree, so a detail added then removed is not counted and a doc only cut back counts as unchanged.
- Kept "--outside-repo" opt-in (reviewer flagged it): requiring an answer on every `done` would refuse all tasks in
  flight and every project's own flow; `done` prints the question on every finish.
- tests/test_setting_checks.py fails at "run.home: its reset for project" here: a machine-state check about
  /home/rycs/runs/proj/s1, unrelated to this diff.

**Not verified**: monitor names and tokens are not detected (no reliable pattern). `done --outside-repo` end-to-end
wiring is not run by a test (only `refusal`).
