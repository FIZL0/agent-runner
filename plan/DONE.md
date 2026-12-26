# DONE — the archive (`./run plan tick <ID>` puts them here)
### Next
- [x] **T220** (follow-up, critical) make the test `tests/test_audit.py` robust: it failed under load in T219's merge gate and passed alone. Find what it races (wall-clock time, shared ports or files, other processes) and remove that, rather than widening a timeout (filed 2026-12-26) | test: tests/test_audit.py
- [x] **T222** (follow-up, critical) make the test `tests/test_key_wake.py` robust: it failed under load in T217's merge gate and passed alone. Find what it races (wall-clock time, shared ports or files, other processes) and remove that, rather than widening a timeout (filed 2026-12-26) | test: tests/test_key_wake.py
