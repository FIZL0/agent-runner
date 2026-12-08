# B1042 lab server: goals request crashed
Reproduced: new check in tests/test_lab.py fetched /goals and got RemoteDisconnected, with an AttributeError
traceback (web_goal._dir: S.C is None). Fix: tools/lab.py answers /goals itself with the fixture's goals (none).
After: check passes, no traceback printed.
**Not verified**: none.
