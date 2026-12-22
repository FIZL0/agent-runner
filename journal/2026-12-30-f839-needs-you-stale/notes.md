# F839 Needs you: fewer leftover and stale items

- New `agent_runner/need_stale.py`, run first in `need_review_sweep.sweep` (Runner Home's sweep of each project):
  - a "couldn't reproduce …; which build / how did you …?" ask unanswered 7 days (its `(asked …)` stamp) is dropped
    as `not reproduced: no answer in 7 days`; `plan._answer` restores it (with the reply noted) when a reply comes later.
  - "Update agent-runner to X" asks: older versions dropped as overtaken by the newest; any whose version is
    installed (`watch_upgrade.installed_version`) is unblocked.
- `outcome_triage.fold_checks`: a check-only outcome card (old backlog included) moves onto the one
  "Try these by hand" card and closes, kept in its history. Runner-checkable checks still get queued by `act` first.
- Tests: tests/test_need_stale.py (all three); outcome/need_review/plan suites pass.

Decision: "close" = plan drop (keeps the id, restorable), since a reply must be able to bring it back.

**Not verified**: not run against the live iFizBox/agent-runner Needs you (would edit their real plans unattended);
covered by unit tests on temp plans only.
