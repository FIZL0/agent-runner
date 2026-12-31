# F926 gate record
- gate_pool writes one JSON line per ended gate to <repo>/.runner/gates.jsonl (entry, gate, host, start, end, minutes, depth, result, suites, first_failed, no_tests).
- Stack depth = gates running when it started (itself counted); the pool does not know the merge stack itself.
- no_tests = failed with no `== tests/...` line in its output.
- waste_work.check takes the record (main: beside run.log; merge_health: this machine's record for its own log) and uses its minutes, gate count floor, deepest, no_tests.
- tests/test_gate_record.py; gate_pool, waste suites pass.

**Not verified**: a real run's gates.jsonl after merges (needs the live run to land merges after this lands).
