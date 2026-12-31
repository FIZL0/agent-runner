# B1365: guard POSIX-only uses in gate_pool, waste_disk, waste_stuck

Before (main): `python3 tests/test_windows_posix_scan.py` failed: gate_pool.py [422], waste_disk.py [87], waste_stuck.py [148] unguarded.
Obvious: the scan names the exact lines; each got an `os.name` guard (gate_pool SIGCONT killpg, the '/tmp' temp root, os.getuid).
After: test_windows_posix_scan ok; test_gate_pool, test_waste_disk, test_waste_stuck pass.

**Not verified**: behaviour on real Windows (no Windows machine here).

Also, after merging main: test_gate_record failed every run here (KeyError on a gate missing from gates.jsonl): the pool published a result before writing its record line, so result() could return first. Now the record is written before the result is published; test_gate_record passes 3/3.
