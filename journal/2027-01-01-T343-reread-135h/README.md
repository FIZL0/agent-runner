# T343

Re-read agent-lab .runner/run.log; paired finished/merged lines: worst is T39 (135.4 h). T39 was queued at 12-26 10:08:29 and silently left the merge queue while T37/T38/B20/B21 queued after it landed; merged only after the restart on 01-01. R259 was wrong (not parked). Filed B1379, noted in plan/merge-health.md.

**Not verified**: the code path that dropped the entry (left to B1379).
