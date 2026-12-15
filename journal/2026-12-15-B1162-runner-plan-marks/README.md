# B1162: runner-made plan marks no longer hold a merge

- Before (main's edits_held.py): `python3 tests/test_edits_held.py` fails: AttributeError: no commit_runner_lines; a
  dirty TODO.md with only a BLOCKED mark has nothing that commits it before `blocked_by_edits` holds the merge, and
  cards() gave one Needs you row per held task.
- Fix: `edits_held.commit_runner_lines` commits the plan's files when every changed line is a task line (add, tick,
  BLOCKED mark); `sched.blocked_by_edits` calls it before deciding. cards() groups held merges by the same edited
  files into one item. After: the suite passes; tests/test_runner.py passes too.
- Why B1157's check missed it: it tested a control reply's DECIDE card, not the merge hold on dirty plan lines; F800
  only committed plan edits inside land(), after `blocked_by_edits` had already held the merge in loop.py.
- Repair session: no code path starts one for an edits hold in loop.py now (it waits in place); with the runner's
  marks committed, the stall that led to repair sessions does not arise.

**Not verified**: the full sched/loop path end to end with a live run (the unit test covers edits_held; test_runner's
blocked_by_edits checks still pass).
