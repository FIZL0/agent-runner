# R200 merge health
Cause: one serial gate; run.log shows 30-32 merges waiting repeatedly (12-30, 12-31) behind a gate that runs ~503 test suites. Wait is queue depth x gate time, not a fault. Nothing filed.

**Not verified**: per-merge gate times (not logged).
