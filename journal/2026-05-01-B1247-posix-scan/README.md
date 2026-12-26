# B1247: tests/test_windows_posix_scan.py fails on main

Before (main, a9b4bbf57): `python3 tests/test_windows_posix_scan.py` fails:
`outcome_limits.py: 1 unguarded POSIX-only uses (allowed 0) at lines [141]`.

Cause: T211 added `HOST_VERSION_SH` with `2>/dev/null`, a shell line run on the
remote host over ssh, not on this machine (same case as B1115's merge_health_runs.py).
Fix: BASELINE gets `'outcome_limits.py': 1` with that reason. After: the suite prints `ok`.

Why B1183's check missed it: B1183 fixed dbus_wire.py's hit; T211's new line landed
afterwards, so it is a new hit, not B1183's one coming back.

**Not verified**: none.
