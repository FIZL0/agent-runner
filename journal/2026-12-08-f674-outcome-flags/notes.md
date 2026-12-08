# F674 outcome by done's flags

- `outcome.py`: `from_flags` builds the outcome from `--result fixed|partial|not-possible`, `--skipped-check/--by`
  (pairs, repeatable), `--leftover`, `--filed`, `--next`, `--did`, `--reproduced`; `refusal` checks them with the
  exact fix. Removed `parse`, `_lines`, `next_idea` (journal Next: scan), `not_reproduced` and its word match,
  the by-hand word regex, and the `missing:` line. No fallback for older reports.
- `--by person|device` checks go on one `outcome-by-hand` item "Try these by hand" (stored in
  notes/outcome/by-hand.json); closing it clears the landed checks. `--by runner` asks per task as before.
- A partial goes to history only with a follow-up (`--filed` ids in the plan, or a split/follow-up item); with only
  `--next` it asks, and `--next` is the queue-able next try.
- `done.py` (not on the task's file list, but the flags live there) gains the flags and calls
  `done_refusals.outcome_refusal`. `goal_loop.py` text says `done --result fixed`.
- Brief text and the bug brief ask for the flags.

Decision: `--reproduced` on a non-B task is refused (the brief says it is for B tasks). A B task without
`--reproduced` is not refused: requiring it broke docs-only bug fixes (test_done_docs) and makes no claim either way.
Review fixes: refusals run on `--blocked` too; `--filed` ids not in the plan are refused with the fix; the run
page's by-hand card shows its checks as steps (need_detail.py one line); brief text test added.
Kept `ANSWERS[1]` wording ("Queue the journal's next idea"): the stored option-tasks and the page match it.

**Not verified**: the by-hand card on the live run page was not screenshotted (no landed by-hand item on this
machine); the need_detail change is a one-line pass-through of the card's checks as steps.
Next: none.
