# B1304a: memory guard spares gates, acts once per machine

- Before (main's code, `git archive main` in /tmp with the new tests/test_watch.py): FAIL "another project's
  AGENT_RUNNER=1 process is not this run's" (runner_procs counted another project's process), then
  AttributeError: no gate_pids (low memory could pick a gate's linker as the biggest process).
- Fix (watch_mem.py): runner_procs counts a process only by our worktree cwd, our AGENT_RUNNER_WORKTREE, or
  AGENT_RUNNER=1 inside this repo; gate_pids marks merge-worktree processes; mem_hogs never picks a gate for low
  memory (proc_max_gb still applies); shortage_turn (flocked file in machine_budget's folder) lets one guard on the
  machine act per 30 s spell. watch.memory_watch uses both. New sessions/gates are already held by machine_budget.hold.
- After: tests/test_watch.py and tests/test_runner.py pass.

**Not verified**: a real low-memory spell with two runs live (would need to starve this shared machine).
