# B1373 test_page_only fails on main

Before (main): `python3 tests/test_page_only.py` -> `FAIL not on Status (its Run card says it), All projects, or from a kept snapshot`.
Cause: F927 (d72f5c507) removed the Status page and dropped 'status' from runOff in 090-live.logic.js on purpose; test_page_only still expected no banner on view 'status'. The test was stale, not the page.
Fix: drop the Status leg of the check. After: all checks passed.

**Not verified**: none
