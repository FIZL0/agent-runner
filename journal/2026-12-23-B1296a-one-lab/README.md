# B1296a: Tools page shows one Lab when the project has its own

- Before (main code, new tests in tests/test_web_lab.py): `FAIL tools/lab/adapter.py is the adapter: None != .../tools/lab/adapter.py`, `FAIL an adapter alone: the built-in Lab shows: False != True`, `FAIL a lab tool with no page keeps the built-in Lab` — check failing on main.
- Fix in agent_runner/web_lab.py: adapter() also looks in tools/lab/adapter.py; new own_tool() reads [run.tools.lab] from the loaded config, and here() (so /lab/here) says false when that entry has a page.
- After: all checks in tests/test_web_lab.py pass.

**Not verified**: iFizBox's live Tools page by hand (its checkout is not under ~/repos here); the test sets the same config shape.
