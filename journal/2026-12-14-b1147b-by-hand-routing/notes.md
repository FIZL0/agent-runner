# B1147b + F798, B1143, B1142: where skipped checks go

## F798 missing-resource rollup
- New module `agent_runner/outcome_limits.py`; `keep_by_hand` calls `rollup` after adding a task's checks.
- 3+ by-hand checks naming one missing machine (`windows-vm`, `apollo host`, `test host`) file one
  low-priority T task "Set up <it> so agents can run checks on it" carrying the checks; they leave the list.
  Later checks for the same machine join that task (no second task).
- Tried first: rolling up phones/watches too. It broke tests/test_outcome_triage.py (phone checks rolled into a
  setup task before triage). Decided: a device in a person's hand is not a setup job; its checks already show
  as one group under the device heading. Only machines (VM, host) roll up.
- Check: tests/test_outcome.py test_rollup passes; all tests/test_outcome_*.py pass.

**Not verified**: none.

## B1143 forbidden resources go by hand
- `outcome_limits.forbidden(c)` reads the rules file (`[run] rules`, AGENTS.md, CLAUDE.md) for "never start/run/
  use/boot … <name>"; a skipped check naming one goes on the by-hand list: a runner check is not moved onto the
  follow-up or the next try, a person check files no "Run the check … on <tool>" task, and rollup skips it.
- Before (code at F798's commit, without the fix), tests/test_outcome.py test_forbidden_by_hand failed:
  `FAIL not moved onto the follow-up`, `FAIL no task filed for the banned VM` (got a Run the check T39 … on
  Windows VM task), `FAIL both on the by-hand list` (got []).
- After: all checks pass; tests/test_outcome*.py, test_task_outcome.py, test_done*.py pass.

**Not verified**: lumen's own AGENTS.md wording not read (other project); the test uses "Never start windows-vm"
as the brief quotes it.
