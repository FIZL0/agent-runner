# B1099 a release's merge gate runs the whole suite
- Reproduced: `pick()` on V85's merged files (CHANGELOG.md, agent_runner/__init__.py, journal/…, plan/*) returned None = ALL suites; new checks in tests/test_test_since.py failed (3 FAIL) before the fix.
- Cause: `agent_runner/__init__.py` is CORE (runs all), and journal/ files are named by no suite (runs all).
- Fix in tools/test_since.py (where the selection lives, not land.py/merge.py as the brief guessed): a .py whose diff only changes its `__version__ = "..."` line counts as unchanged; journal/ and release-notes/ need no suite.
- Test put in tests/test_test_since.py (the suite of tools/test_since.py) instead of a new tests/test_land.py: that name would be picked for every land.py change.
- After: a scratch repo's version+CHANGELOG+journal diff lists no suite; code beside the version line still picks its suite.
**Not verified**: the next real release's gate time (needs a release to run).
