# B1192 Left-behind notes never make a Needs you card

Before (main code): new test `test_leftover_beside_hand_and_next` in tests/test_outcome_triage.py FAILED on main:
`FAIL no leftover card, only the by-hand list` (got cards outcome-F77, outcome-T75, outcome-by-hand) — T75-shaped
outcome (partial, filed follow-up, by-hand check, leftover) and an acted+settled leftover-only file both made cards.
F791's check missed it because its test only had a leftover with no by_hand/next, and settle_backlog skipped
settled+acted files.

Fix: `left_behind_only` ignores by_hand and next (fixed, no runner checks left); settle_backlog moves a settled and
acted leftover-only file to history; found a KeyError ('filed' missing in old files) that silently stopped settling
there, fixed too. on_done says "kept in its history" for a fixed leftover-only outcome; brief line changed.
After: the same test passes; test_task_outcome, test_brief, test_outcome* pass.

**Not verified**: the live lumen card (other project's runner); it closes on its next listing by the same rule.
