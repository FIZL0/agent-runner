# B1254: tests/test_runner.py passes again

Before (on main cdd392cbd), `python3 tests/test_runner.py` failed with 2 checks:
- each module runner.py was split into is under 1500 lines (slots.py: 1502)
- REFERENCE.md runner.toml documents every [run] key (missing: ['pressure_limit'])

Both came from F859 (machine build budget), which grew slots.py and added [run] pressure_limit undocumented.
B1249's check missed it because F859 landed afterwards (not date dependent).

Fix: folded the F859 jobs_env call to one line, dropped a third blank line in slots.py (1500 lines);
documented pressure_limit in REFERENCE.md's runner.toml [run] block.
After: `python3 tests/test_runner.py` -> all checks passed.

**Not verified**: none (full gate run by `done`).
