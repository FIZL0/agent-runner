# B1205 test_windows_posix_scan fails on main
Before (main c5172371e): `python3 tests/test_windows_posix_scan.py` failed: "sudo_steps.py: 1 unguarded POSIX-only uses (allowed 0) at lines [19]".
Cause: F797 (cba8b9be3) added an askpass shell script string holding `</dev/null`; it runs under sh for sudo, never on Windows. Obvious: the scan counts a string constant.
B1183's check missed it because B1183 landed before F797 added sudo_steps.py; this is a new hit, not the old one.
Fix: baseline entry 'sudo_steps.py': 1 with the reason. After: the suite prints ok.
**Not verified**: none.
