# B1139 drop leftover/<ID> once the task lands

Reproduced (obvious): no code anywhere deletes leftover/* branches (`grep -rn "leftover/" agent_runner/` shows
only creation and reading), so after a retry brings the saved files over and the task lands, leftover/<ID> stays
locally and on origin. On main the new test fails (drop_leftovers does not exist).

Fix: `done.drop_leftovers(tid, cwd)` deletes leftover/<tid> and leftover/<tid>-N (not leftover/<tid>2…) locally
and on `[git] push` (gitops.drop_remote). `land.record_landed` calls it when the task landed ticked (not part or
blocked: then the leftover may still be needed). One line in land.py beyond the listed files, needed to call it.

Test: tests/test_done.py test_drop_leftovers_b1139 passes.

**Not verified**: the remote delete on a real origin during a live landing (no live run here); drop_remote is the
same helper other drops already use.

Retry (second session): earlier attempt failed to merge on CHANGELOG/plan conflicts; reapplied only the code diff onto current main. test_done passes.
Third session: reapplied the code diff with git apply onto current main (a whole-file checkout would have reverted newer main code). test_done passes.
Fourth session: applied only the B1139 files from wip/B1139-3 as a patch onto current main (main has no drop_leftovers: the test fails there with ImportError); test_done passes, land imports.
