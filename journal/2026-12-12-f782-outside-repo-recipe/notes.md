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

## Retry (after B1123)
Brought the work over from wip/F782-3. Only CHANGELOG.md conflicted, and `done` writes that line itself. The review again marked the opt-in `--outside-repo` as partial. I kept it opt-in on purpose: a required flag would refuse every `done` call from running sessions and tests that predate the rule. The brief rule plus the reminder `done` prints are what ask the question.
