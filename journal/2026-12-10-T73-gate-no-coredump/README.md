# T73 gate commands run with core dumps off

Did: `shell()` in agent_runner/gitops.py now sets RLIMIT_CORE to 0 in the child before it starts (preexec_fn; not on Windows). Added tests/test_gate_no_coredump.py: a SIGSEGV still gives rc 139, and `ulimit -c` prints 0.

Finding (omarchy-corsairai, core_pattern pipes to systemd-coredump): with the limit at 0 no core is stored (`coredumpctl list` shows COREFILE `none`). But systemd-coredump still journals "terminated abnormally without generating a coredump" under MESSAGE_ID=fc2e22bc6ee647b6b90729ab34a250b1, so omarchy-crash-watch would still show the toast. Result: partial.
Ideas: PR_SET_DUMPABLE 0 does not help, because exec sets it back. What could work: omarchy-crash-watch skips entries with COREFILE=none or with an agent-runner scope (COREDUMP_UNIT/CGROUP). Another option is a coredump.conf drop-in, but that changes the whole machine.

**Not verified**: macOS (no machine here).
