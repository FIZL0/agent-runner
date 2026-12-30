# B1324 test_goal_web fails on main
Before (main ab693f020): `python3 tests/test_goal_web.py` failed: AttributeError: 'NoneType' object has no attribute 'notes' in control_misc.prune_notes (state.C is None when a snapshot is built without a runner loaded).
Obvious: C113 (18e185dfb) added prune_notes calling state.C.notes() unguarded, landed after B1249; B1249's check was about test_off_limits, a different failure, so it could not catch this.
Fix: prune_notes returns 0 when state.C is None. After: suite passes.
**Not verified**: none
