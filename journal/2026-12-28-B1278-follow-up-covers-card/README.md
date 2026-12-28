# B1278: a follow-up task covers a Needs you card or by-hand check

Reproduced on main: new test `test_follow_up_covers` in tests/test_outcome_triage.py failed before the fix:
`FAIL a queued next try closes the card, got ['outcome-B695', 'outcome-B700', 'outcome-B711', 'outcome-by-hand']`,
`FAIL a landed task that drops it closes the card` and the history note missing (FileNotFoundError on outcome-history/B695.json).
After the fix: all checks passed (B695 and B711 close with a history note naming B698/B716, B700 that is only mentioned keeps its card, by-hand list shows only B768a's check, not B768's).

Why F851's check missed it: F851 only re-sorted each task's own checks (anywhere vs on-device) and never compared checks across tasks; duplicates were only spotted by identical words (`_same`), and outcome cards were never compared with the plan at all.

Fix: outcome_triage.covered_by (next try `Next try at ... (ID)`, or drop/replace/remove/supersede/instead of ID within a few words), applied in settle_backlog to every waiting card (also the already-settled ones), and drop_replaced_hand in settle_hand (landed split ID+letter, next try or replacer replaces the original's checks).

Not verified: the live iFizBox Needs you list (another project's runner state); the same rule settles it on its next pass.
