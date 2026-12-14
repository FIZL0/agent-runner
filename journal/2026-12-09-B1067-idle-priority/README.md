# B1067 a run nobody uses yields the CPU

Reproduced: on the base (1c2db4b) nothing changes a run's priority; tests/test_low_priority.py fails there
(no agent_runner/in_use.py). After: passes.

Did: plat.low_priority(on) / plat.is_low_priority(pid); agent_runner/in_use.py (in_use(), apply()) called
on every loop tick.

Found and changed course: SCHED_IDLE as the brief said works going down, but an unprivileged process cannot
go back to SCHED_OTHER (EPERM; RLIMIT_NICE is 0 here, `ulimit -e`). So on Linux with cgroup v2 + systemd the
run's tree goes into a transient scope of its own (busctl StartTransientUnit, PIDs) and its `cpu.idle` is
switched 1/0: reversible, and later sessions inherit it. SCHED_IDLE per thread stays as the fallback
(and nice 19 on macOS); Windows left out.

"In use" = its tmux session attached, else the run on a terminal (stdin a tty). AGENT_RUNNER_IN_USE=0/1 overrides.
The run page / control session activity is not read: nothing records page activity today.

By hand: `ps ... cls` shows TS under the cgroup way; check with `cat /proc/<pid>/cgroup` and that scope's cpu.idle.

**Not verified**: macOS/Windows paths (no such machine); a real game-load comparison.
