# F731b lanes

Added agent_runner/lanes.py: lane = `lane/<name>` branch; a task targets one with `| lane: <name>`; per-lane queues (main queue excludes lane tasks); merge target; `syncs_with_main` always False; `names`/`create` via git (create never moves an existing lane). tests/test_lanes.py covers it with a temp repo.
Task files are lanes.py and its test only, so the scheduler/merge/plan add wiring is filed as F732.

**Not verified**: the run loop does not use lanes yet (F732), so no end-to-end run with a lane task.
