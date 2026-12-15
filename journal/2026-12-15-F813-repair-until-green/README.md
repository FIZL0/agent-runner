# F813: repair a failing merge until its gate passes

- `gate_pool.until_green` / `repair_rounds_max` / `ASK`: repair rounds in a row (`[run] repair_rounds`, 8), each
  given the last failure; a why starting with `ASK` (a decision, repairs off, agent held, main's own failure, a
  flake) stops at once.
- `merge.batch_test` (merge alone): one repair became up to 8 rounds, each on top of the last round's fixes;
  a rewritten merge or loose edits are put back to the last good commit and redone.
- `merge_run._repair_in` (merge queue): a conflict is joined (changelog) or given to a fix session before
  giving up; a gate that failed only on the clash requeues without a repair; repairs loop with `until_green`.
- `merge_fixable.conflict_redo`: a release (V…) left in conflict always starts again fresh.
- Tests: `t_until_green` (gate pool), `t_repair_until_green` (queue run: gate fails a test and the
  changelog conflicts, first repair rewrites the merge; ends merged, nothing parked), V redo in test_merge.
- Tried: first version gave up after a successful join (files list not cleared); fixed.
- Files outside the brief's list (merge.py, merge_run.py, merge_fixable.py, config.py) were needed: the
  parking logic lives there, not in runner.py.

**Not verified**: a real repair agent session over several rounds (tests fake the session); 8 rounds can
cost up to 8 sessions per failing merge, unmeasured.
