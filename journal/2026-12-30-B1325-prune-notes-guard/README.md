# B1325 prune_notes with no config

Could not reproduce: main already has the guard (B1318, control_misc.prune_notes returns 0 when state.C is None).
tests/test_web_work_upnext.py and tests/test_web_work.py both pass on this branch (= main). No code change.

**Not verified**: none.
