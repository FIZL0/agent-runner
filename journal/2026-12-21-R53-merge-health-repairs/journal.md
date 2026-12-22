# R53 merge health: 67 repairs, 24 evictions

Read .runner/run.log (2026-12-20..21).
Cause: racy tests in parallel gates, not a merge-queue fault. Failing gates named in the log:
tests/test_merge.py (test_edits_held wrote asks/B7.json in the real checkout; fixed by B1186),
test_end_orphans racing another gate's end_orphans, the done.gate test with a 0.5s command_timeout racing python startup,
test_plan test_done_gate timeout, test_windows_posix_scan (B1183). Each is already fixed (repairs F767g, F829a; B1186; B1183).
The count is inflated: one failing task is counted up to 5 times in seconds (B1139 4 x "repair did not fix it, committed nothing" in 35s, 17 such in the day)
because a repair session finds nothing to fix in a flake and the 4-attempt loop runs it again.
Last gate failure 18:51, after which none. No product change, no follow-up filed: fixes landed; the finding clears as the 24h window rolls.
**Not verified**: whether the gate stays quiet over a further day (time only tells).
