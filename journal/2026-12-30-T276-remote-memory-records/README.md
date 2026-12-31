# T276: remote hosts' memory records in merge health

Ran the check F871b skipped. Finding: merge health only used this machine's memory records (machine_budget.held());
runs on ssh hosts (omarchy-desktop) got none, so a short remote machine would still be told to raise gates_max.
omarchy-desktop keeps no held.jsonl yet (checked over ssh), so there was no real remote record to read.

Did: added `parse_held` and `remote_held(host, run)` in merge_health.py (reads the host's held.jsonl over ssh; none
when missing or the host is down), with tests, and showed check() advises fewer slots for a remote run given them.
Wiring it into gather/tick lives in merge_health_runs.py, outside this task's files: filed F884.

**Not verified**: a real remote held.jsonl (omarchy-desktop has none); t490 not reachable (name resolution).
