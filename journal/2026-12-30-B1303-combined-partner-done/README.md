# B1303: a combined partner's done no longer ends the session

- Reproduced on main: new test `test_partner_done_keeps_slot` in tests/test_combine_tasks.py FAILED on main
  ("after the partner's done the slot is not marked finished", "so the stop hook still gives background commands their grace").
- Fix: done.finished() touches finished_mark only when every task in AGENT_RUNNER_TASKS is done or blocked
  (ids kept beside the mark in `slotN.finished.ids`, keyed by the task list). All readers of the mark (watch_stop,
  loop, cap_hold, fallback, tools) read the same file, so they all see it. After the fix the test passes.
- Why B1245's check missed it: it tested gate trimming of idle/running gates, never a combined session where a
  partner's done touched the slot's mark while the lead was still running.

**Not verified**: a live combined session on a real run (needs two ready tasks on one file in a real slot);
the unit test covers done.finished and watch_stop.finished directly.
