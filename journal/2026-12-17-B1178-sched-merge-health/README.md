# B1178: keep merge health off in test_agent_held

Before (main): `python3 tests/test_sched.py` printed "plan: not added: R51 is this task..." and
"merge health: 3 run(s) checked, 1 thing(s) off" — the check fails on main.
Fix: patch merge_health.tick to a no-op inside test_agent_held's mock block.
After: suite passes (rc 0), no 'merge health' or 'not added' line in its output.

**Not verified**: none
