# B1145: tasks blocked on the same ask are one Needs you item

Before (main's code): the new test_same_ask in tests/test_plan_wait.py blocked T2, T4, T7 on
"Log in to Discord Phoenix on this computer" and `needs_lines` gave three separate lines
(`T2 - Log in to Discord…`, `T4 - …`, `T7 - …`): the check "one Discord line" failed on main (and settle_same did not exist).

Fix:
- plan_wait: ask_key (BLOCKED/CONFIRM, wording normalised with outcome_fold's cause words), fold_same, same_ids,
  settle_same, same_as_why.
- plan.needs_lines folds same asks into one line with "(N tasks)" (feeds `needs`).
- plan confirm/change/shelve settle every task asking the same.
- done --blocked --same-as ID copies ID's ask so the task joins its item.
- The run page already folds same-cause cards (F793), so ui_model_need was left alone.

After: test_plan_wait passes (one line with (3 tasks), confirm reopens all 3, the unlock ask stays its own line,
--same-as joins). need/plan/done/cmds/outcome suites pass.

Decision: exact match of normalised words (not F793's fuzzy match) for settling, so one answer never reopens an unrelated task.

**Not verified**: `status`'s own Needs you lines (status.py not changed; it does not use needs_lines); the CLI path
of `plan confirm` was not run end to end, only the settle_same it calls.
