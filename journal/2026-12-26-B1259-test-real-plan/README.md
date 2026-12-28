# B1259: a test edited the real plan through merge health

- Reproduced on main: new check `no_real_plan` in tests/test_merge_health_looks.py (HOME pointed at a
  real-looking agent-runner project outside the suite temp root, plus a fake ssh host) FAILED on main:
  "no real plan: the project outside the temp root ran no plan command" and "no ssh host was reached".
- Fix: `_plan_targets` returns nothing when AGENT_RUNNER_NO_PLAN_TARGETS is set and no home is given;
  tests/_check.py sets it for every suite. Same check passes after.
- B874 blame: the tests' git name is now `test <suite>`; a suite's B874 check counts only commits named
  for itself (or the old plain `test`), so another suite's stray commit no longer fails it.
- Ran test_merge_health_looks, test_merge_health, test_sched: pass.

**Not verified**: the exact suite that made commit 1010522704 was not identified; the guard covers all
suites, so it no longer matters. The check is function-level (drop_cleared/queue_looks), not a full loop.Run.
