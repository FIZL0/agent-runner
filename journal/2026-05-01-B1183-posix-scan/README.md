# B1183 test_windows_posix_scan fails on main

Before (main 9137c6696): `python3 tests/test_windows_posix_scan.py` fails:
`dbus_wire.py: 1 unguarded POSIX-only uses (allowed 0) at lines [211]` (os.getuid in D-Bus AUTH EXTERNAL).

Cause: F821 (tray icon) added the new module agent_runner/dbus_wire.py after B1072 landed.
Why B1072's check missed it: B1072 fixed a different failure on an older main; this module did not exist then.

Fix: dbus_wire.py speaks to the Linux D-Bus session bus over AF_UNIX; it is Linux-only by nature,
so it goes in the scan's baseline with 1 allowed use (same as merge_health.py).

After: the suite prints `ok`.

**Not verified**: none.
