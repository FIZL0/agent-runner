# F915 gate pool uses the kept pass per exact tree

The merge queue's pool (merge_run -> GatePool) never looked at <notes>/gates/<key>.pass, only the old
`merge.merge_gate` path did. GatePool now takes `kept(dir)` (default with a repo and a loaded Config:
merge.gate_key's pass file): after prepare, a tree with a pass file passes at once; a passing gate
(not cancelled/paused) writes it. Test: tests/test_gate_pool_cache.py.

**Not verified**: a live run reusing a pass (needs real queue traffic); covered by the unit test only.
