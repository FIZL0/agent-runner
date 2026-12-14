# B1088: release and fix-ahead merge wait for each other

Live, after a forced restart: `V81: waits for C94 to merge first` (fix-ahead: C94 had been fixed ahead in the
same files, so it sat in `FIXING`) while `C94: waits to merge: V81 is releasing` (`hold_for_release`). Neither
could move. Before that the same shape held with T48 instead of C94.

Fix: `hold_for_release` marks the waiting task in `ON_RELEASE` (and wakes the fix-ahead waiters);
`fixing_ahead_of` (the fix-ahead wait) skips such a task when the one waiting is a release. Other tasks wait
as before.

Reproduced: the live log above (before); tests/test_release_fix_wait.py shows the release now goes on (after).
tests/test_merge.py passes.

**Not verified**: the full gate on a live run of this exact cycle; main's gate was red at the time (the
watch_usage status crash), which held other merges too.
