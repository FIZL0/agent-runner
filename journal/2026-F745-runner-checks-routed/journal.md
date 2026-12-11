# F745: runner-checkable skipped checks are not asked

- outcome.py `route_runner_checks`, called from `on_done`: a --by runner check naming CI (CI, GitHub Actions, workflow) is dropped and left to [run] ci_watch after the merge; with --filed, the check is noted on the first filed task (`plan.note`); with only --next, it is added to the next idea's text. Only the rest makes a card. `done` prints where each check went.
- done.py needed no change: it already passes the outcome through `on_done`.
- Test: tests/test_outcome.py test_runner_checks_routed.

**Not verified**: that ci_watch actually watches the project's workflow; this only stops the card, it relies on the existing ci_watch setting.
