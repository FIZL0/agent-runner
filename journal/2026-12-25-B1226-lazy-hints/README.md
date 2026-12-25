# B1226 tests/test_lazy_hints.py fails on main

Before (main b9e9994f8): `python3 tests/test_lazy_hints.py` -> `FAIL B938: New chat shows [c]`, 1 failed.

Cause, obvious: F841 (baf777c82) moved New chat's lazy key from c to N (c now opens Chats) and changed
189-lazy.css's `[data-new]` hint to `[N]`, but only updated tests/test_lazy.py, not this suite.
Fix: the test now expects `[N]`. After: suite passes, 0 failed.

B1183 was about a different suite (test_windows_posix_scan.py); its check never ran this one, so it could not miss or catch this.

**Not verified**: none.
