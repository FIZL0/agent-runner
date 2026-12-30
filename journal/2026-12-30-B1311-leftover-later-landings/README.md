# B1311: leftover follow-up names later landings on the same files

Why B1298a's check missed it: test_beyond's saved extra was a file no other task touched, so there was never a
later landing by another task on the saved branch's files (the iFizBox B803a/B806 case).

Before (main code, new tests added first): `python3 tests/test_leftover_retry.py` ->
"3 FAILED: it names the task that landed on the same files / and its commit / and says to end with no change".

Fix: `later_landings()` lists commits on the branch after each saved ref's merge base touching that ref's files,
whose subject starts with another task id; `_settle` names them (id + short commit) in the follow-up, tells it to
compare first and end as done with no change when covered, and files it low. Still always filed; branch kept.

After: same suite, "all checks passed" (incl. the no-later-landing case staying normal).

**Not verified**: not run against the real iFizBox repo (other machine's data); relies on task commits'
subjects starting with the task id (a project policy here).
