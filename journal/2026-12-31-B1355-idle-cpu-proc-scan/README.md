# B1355: an idle run's CPU: whole-/proc scans every tick

## Before (main's code)
- Demo run (`run demo`, empty TODO.md, no slot busy), measured from /proc/PID/stat over 600 s on this
  desktop (about 4800 processes): 858 ticks = **1.43% of a core**; main thread 479 ticks, memory_watch ~0.2%.
  The 5% bar did not fail here; T317's 5-8% was on a machine state with more processes (the cost scales with
  the machine's process count, which is also why it "rose" and why B1352/B1319/C113's checks missed it: they
  fixed page snapshot work and log reads, never the per-tick /proc scans, and measured on quieter machines).
- Sampling profiler (sitecustomize thread, sys._current_frames every 10 ms, 4 min): the main thread's busy
  samples were mostly `in_use.apply -> plat.low_priority -> _cgroup_idle -> _tree_pids`, which reads
  /proc/*/stat of every process on the machine every tick; memory_watch's were `runner_procs` reading
  cwd, environ and status of every process every 10 s.
- Micro-bench: low_priority 62 ms/call, runner_procs 53 ms/call.
- New test tests/test_idle_scan.py run against main's plat.py/watch_mem.py: FAILS ("no whole-/proc scan when
  the cgroup is already the run's own"; "the second look read no environment (373 then 373)").

## Fix
- `_cgroup_idle`: check the cgroup's processes are ours by walking each one's parents (`_below`); the
  whole-tree scan runs only when the tree has to be moved into its own scope.
- `runner_procs`: environment read once per process (cached by pid + /proc dir ctime), status only read for
  processes that are ours.

## After
- Same test passes. low_priority 2.9 ms/call, runner_procs 26 ms/call steady.
- Same demo run, 600 s: 529 ticks = **0.88% of a core**; main thread 206 ticks.

## Not verified
- The 5-8% figure on T317's machine state: not reproducible here (only 1.4% before); the measured drop is
  on this desktop only.
