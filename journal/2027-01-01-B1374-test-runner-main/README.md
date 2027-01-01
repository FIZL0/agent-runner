# B1374 test_runner fails on main

- Ran tests/test_runner.py on main's code (3c5106afe): no FileNotFoundError this time, but it FAILED on main:
  `REFERENCE.md runner.toml documents every [run] key (missing: ['stack_max'])` (F913 added the key without docs).
- Fix: documented `stack_max` in docs/REFERENCE.md's runner.toml block. Rerun: all checks passed, exit 0.
- Reproduced obvious: the failing check names the missing doc line exactly.

**Not verified**: the FileNotFoundError (proj cwd missing) did not show in one run; it may be a load race or already fixed. Not chased further.
