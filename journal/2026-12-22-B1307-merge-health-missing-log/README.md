# B1307 merge health: a missing run.log dropped a whole host

- Before (main): new test in tests/test_merge_health.py runs remote_logs' script with sh, raising on nonzero exit like ssh_run; with the last path missing it failed: `RuntimeError: exit 1`.
- Fix: the script ends with `; true`. After: `ok remote logs (B1307): a missing last run.log keeps the others`.
- Why F859's check missed it: F859 was about pressure files and job starts (cores), never merge health's ssh log read; its checks never ran remote_logs' script, and the old remote_logs test used a fake run that always succeeded.

**Not verified**: a live ssh host read (the test runs the same script locally with sh).
