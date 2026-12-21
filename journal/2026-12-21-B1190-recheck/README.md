# B1190 recheck: an ask the runner rechecks by itself (first part)

Split: B1190a (done --recheck flag), B1190b (until_watch rounds + land commit), B1190c (brief + REFERENCE).
This part: agent_runner/recheck.py (keep, of, refusal, round_) and tests/test_recheck.py.

Why T69's check missed it: T69's check was "look of the two dropdowns in a browser", a look at the page; it never
covered an ask fixed elsewhere (iFizBox T212), and nothing in the runner rechecked a BLOCKED ask at all.

Before (main): `python3 tests/test_recheck.py` fails: ImportError: cannot import name 'recheck' (no way to recheck an ask on main).
After: all checks passed (BLOCKED and CONFIRM stay listed while not yet, reopen with a note once passed, CONFIRM not
ticked, a cannot-run check adds no until card, answering by hand drops the recheck, DECIDE refused).

Slip found and fixed: asks.ask_file() with no config resolves from the cwd, so the first test run wrote T1/T2/T4.json
into the main checkout's .runner/asks; removed them (mine, same minute), and recheck now uses S.C.

**Not verified**: nothing calls round_ yet in a live run (that is B1190b); not wired to done (B1190a).
