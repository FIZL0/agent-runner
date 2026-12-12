# F776 Verify fixes reach the user (GitHub issue #17)

Built on the existing F648/F674 `--reproduced` flag rather than a new mechanism:
- `done` now refuses a bug (B) task with no `--reproduced` (not when `--blocked`); new value `obvious` for a plain code fix.
- The bug brief (brief.BUG_PROMPT) says the three cases once: obvious fix; anything the person saw needs a check failing on main on their target first; a device bug ends `--reproduced no` + a by-hand `--skipped-check --by device`, stays under Needs you until confirmed. Repeat reports name the ticked task and say why its check missed.
- Control guide (queue topic) says the same for filing bugs and repeats.
- The not-reproduced Needs you card gets a "Still broken" button; that button or a reply like "still broken …/again/did not fix" queues a high B task "Still broken after <ID> (…)" with the person's words, the old task's files, and the ask to explain why the old check missed.

Decision: "reopens that task" is done by filing a linked high-priority B task, not by moving the ticked line back to TODO: the plan has no untick of a landed task, and a new id keeps History honest.

Tests: test_task_outcome, test_bug_reproduce (new still-broken end-to-end), test_done_docs (B calls now pass `--reproduced obvious`).

**Not verified**: the button on the live run page (no rendered look check; the card's options list comes from `buttons()`, which is tested).
