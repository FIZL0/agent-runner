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

Decision: `--reproduced` on a non-B task is refused (the brief says it is for B tasks).

**Not verified**: the run page's rendering of the by-hand card's `checks` list: need_detail/page code was not
changed, so the card shows its summary and the one answer; the per-check list shows in `detail` text only.
Next: render `card()['checks']` on the run page's outcome card if it reads poorly.
