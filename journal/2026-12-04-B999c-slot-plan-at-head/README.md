# B999c: slot worktree plan file older than its HEAD

Next: if it shows again, the log line "differed from its HEAD after the checkout; put back" names the slot; find the writer of the stale copy.

- Read slot_prep.build, slots.start, plan_guard.ensure_line, plan._commit, plansync: every git step resolves the
  ref and writes files from the same commit; I found no code path that writes an older TODO.md into a slot.
  The person's note confirmed: HEAD's tick logic keeps V6; the slot's working-tree file lacked it and `done` staged it.
- Mechanism reproduced (tests/test_slot_prep_race.py): a stale copy whose stat matches the index entry, with the
  index written later, passes for clean; `git checkout -B` keeps it, so HEAD is the plan commit and the file is not.
  On main's code that state stays (the test's "the bug" check); the fix restores it.
- Fix: `slot_prep.at_head(d, paths)` compares TODO.md and DONE.md to HEAD by content (hash-object) after the
  task's checkout in slots.start, removes and checks out any that differ, and logs it.

**Not verified**: the exact writer of the stale copy in the opentennis run (logs not on this branch to replay);
reproduced: partly — the state, not the original race's timing.
