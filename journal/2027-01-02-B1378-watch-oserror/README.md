# B1378 stop_now.watch dies on a removed repo

- Added tests/test_runner.py test_watch_gone_repo_b1378: runs stop_now.watch in a thread with S.forced raising FileNotFoundError.
- Before the fix (main's code): `FileNotFoundError: repo removed` in the thread, `FAIL B1378: watch survives a removed repo`.
- Fix: stop_now._forced() wraps S.forced() and treats OSError as not forced; used everywhere in stop_now.py.
- After: `ok   B1378: watch survives a removed repo`.

**Not verified**: the original load-only occurrence at the end of the full suite was not recreated; the test forces the same exception directly.
