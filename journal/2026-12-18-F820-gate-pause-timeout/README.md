# F820 gate timeout skips paused time

GatePool._shell now waits with pause_hold.communicate (existing helper, B1066) instead of p.communicate, so time the run was paused (held_total) moves the deadline on. Added t_pause_timeout to tests/test_gate_pool.py: a gate SIGSTOPped 4 s past a 3 s cap passes; an unpaused 30 s gate with a 1 s cap times out. pause_hold.py needed no change.

**Not verified**: a pause made by another run through the shared PAUSE file only counts in this run once this run follows it (its SINCE); not tested separately.
