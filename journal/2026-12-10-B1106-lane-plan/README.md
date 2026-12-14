# B1106 lane queue read from the main plan

- Reproduced: new check in tests/test_lanes_wiring.py (a lane branch's plan lacks F9, the main plan has it) failed on main's code: F9 not in open_tasks('lane/beta').
- Fix: sched.lane_plan_text reads the default branch's plan for a lane/NAME branch; sched's `plan_text` name points to it, so every pick reads the lane queue from the main plan. Same check passes now; test_sched passes.

**Not verified**: a live run on a real lane branch (no lane in this repo); covered by the unit check only.
