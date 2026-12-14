# B1142 + B1143: skipped checks that must not become follow-up tasks

## B1142
Why B1016's check missed it: B1016 was dropped (replaced by F674) and its tests covered the openmx outcome-word
cases; the check-task path (outcome_triage.settle queuing "Run the check X skipped: ...") came later (F735) and no
test ever ran a "Run the check" task's own skipped check back through it, so the chain T24->T26->T28->T38 grew.

Fix: outcome.to_hand, called in on_done before routing: on a task whose title starts "Run the check", every
runner-skipped check moves to the by-hand list, kept `settled` so settle_hand never queues it again.

Before (main's agent_runner, this test file, in /tmp/b42m): `python3 tests/test_outcome_route.py`
  FAIL no further Run the check task
  FAIL the check is on the by-hand list
After: all checks passed.

Simplification: "same check for the same reason" is read as "any check a Run-the-check task skips": such a task
exists only to run its check, so skipping it again is the same skip.

## B1143
outcome.forbidden reads the project's rules file (guide.rules_file) for "never start/run/boot/launch/use X";
a skipped check naming X goes by hand, not to a follow-up.
Before (main code): tests/test_outcome.py
  FAIL no follow-up task for the forbidden check
  FAIL it is on the by-hand list
After: all checks passed.

**Not verified**: not run against lumen's real AGENTS.md (other project; the test uses its rule's wording).

fails on main: python3 tests/test_outcome.py (B1143 test) showed FAIL no follow-up task for the forbidden check; FAIL it is on the by-hand list
