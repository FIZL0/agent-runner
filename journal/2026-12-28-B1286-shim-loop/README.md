# B1286 container shim execv loop

- B1294 (landed meanwhile) already made `real()` skip shims of the exact shape `shims()` writes, so most of the loop was gone on main. What remained: pause/resume/stop passed `shims=''`, a shim of another shape (other shebang, another copy) still counted as the real engine, and `wrap()` had no guard.
- Before (main's containers.py + this branch's tests): `python3 tests/test_containers.py` → `FAIL real skips a shim of another shape` (1 failed). An earlier session saw, before B1294, `docker ps` through two shim folders with E_SHIMS unset hang until a 20 s timeout.
- Fix: `is_shim()` spots any containers.py `wrap` script (or the file itself); `real()` skips them whatever E_SHIMS says; pause/resume/stop call `real(eng)`; `wrap()` refuses (exit 126) to exec a shim.
- After: all tests pass, B1294's tests kept (the wip attempt had dropped them).

**Not verified**: the leaked processes on the live machine were not killed by this task (not ours to kill by pattern).
