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
