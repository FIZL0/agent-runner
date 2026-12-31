# F884 merge health reads ssh hosts memory records

gather(held=) fills each remote run with remote_held(host) (one extra ssh call per host with runs); run_check merges in this machine records for local runs and passes held to check().
Test: tests/test_merge_health_runs.py with a fake ssh run.

**Not verified**: a real ssh host (none set up with held.jsonl here); covered by the fake run.
