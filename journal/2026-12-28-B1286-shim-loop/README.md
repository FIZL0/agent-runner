# B1286 container shim execv loop

- Before (main code + new tests): `python3 tests/test_containers.py` failed: `real skips shims with E_SHIMS unset` got the other shims folder's docker; then `docker ps` through two shim folders with E_SHIMS unset hung until `TimeoutExpired: Command '['docker', 'ps']' timed out after 20 seconds` (the execv loop).
- Fix: `real()` walks PATH and skips any file that is a containers.py shim (`is_shim`), whatever E_SHIMS says; pause/resume/stop no longer pass `shims=''`; `wrap()` refuses (exit 126) to exec a shim.
- After: all tests pass, incl. pause/resume/stop with shim folders first on PATH.

**Not verified**: the leaked processes on the live machine were not killed by this task (not ours to kill by pattern).
