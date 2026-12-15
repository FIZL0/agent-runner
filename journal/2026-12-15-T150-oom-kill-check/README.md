# T150: real oom-kill check for B1161b

Ran a real kernel OOM kill in a systemd user scope, the way a run is started (systemd-run --user --scope):
`systemd-run --user --scope -p MemoryMax=20M -p MemorySwapMax=0 python3 -c <allocate forever>` -> Killed, rc 137.
Then `home.death_why(<start time>)` returned:
"run-p2152686-i73399589.scope: The kernel OOM killer killed some processes in this unit.; run-p2152686-i73399589.scope: Failed with result 'oom-kill'."
So the cause Home logs for a died run is read right from a real oom-kill. The restart itself is covered by
tests/test_home_runs.py (died_run_is_restarted, a real SIGKILL of a lock holder).

**Not verified**: OOM-killing this machine's own live run under agent-runner-home.service: that run carries the
other agents' sessions, and killing it would end their work. The scope above stands in for it (same systemd path).
