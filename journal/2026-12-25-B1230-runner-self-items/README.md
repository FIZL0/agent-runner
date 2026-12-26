# B1230: runner's own state never reaches Needs you

Reproduced first: tests/test_outcome_self.py on main's code (before the fix) failed:
`FAIL T193 does not reach Needs you`, `FAIL T188 does not reach Needs you`, `FAIL T169 does not reach Needs you`
(act() left them with result partial / check skipped / not possible), and version_of was missing.

Fix: `outcome_limits.runner_self/version_of/version_passed`; `outcome_triage.act` closes an item about
agent-runner's upgrade, restart, version or run-log evidence (repair-then-land) with a history note, before the
person-only test. A version item's note says the installed version passed it. Same suite now passes; all
tests/test_outcome*.py pass.

**Not verified**: the version is the local installed one (`watch_upgrade.installed_version`), not every host's
version over ssh; items close either way since the runner upgrades itself (auto_upgrade). A [run.checks] check
watching the log for 'repaired' then 'landed' was not added; the item closes with a note instead.
