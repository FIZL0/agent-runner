# C106 split outcome_triage
- Moved the F793 fold area (same_cause, fold_same_cause, folded) to agent_runner/outcome_fold.py; outcome_triage re-exports it, so callers are unchanged. New tests/test_outcome_fold.py. No behaviour change.
- The open tasks (B1147, B1147a, F799) change settle / settle_hand / settle_backlog, which stay in outcome_triage.py, so their files lines are unchanged. F791 is already done. Further split of settle_* not done: one area, the tasks overlap in it.
**Not verified**: none
