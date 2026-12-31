# T310: tests/test_needs_explained.py robust under load

What failed: B1323's merge gate (2026-12-31 09:07), batched with R196, F890a, B1335; passed alone. The gate's output was
not kept (no .runner/gates/*.failed or /tmp log shows a failing run of this suite; all 26 kept runs pass). Minutes later the
run log says a gate "had a process killed (signal 9 or low memory)": the likely cause is a node child killed under memory
pressure, and this suite started about 30 node processes (one per `body()` popup check).

Looked for races: the shot server binds port 0 on 127.0.0.1 (no shared port); token and notes are in the test's own temp
repo; the joined page in /tmp is written atomically and keyed by its hash; the popup drivers' fetches are mock promises.
The one wall-clock element: `await wait()` in test_full_task was a 10 ms setTimeout.

Done:
- `bodies()`: test_popup and test_fold draw all their popups in one node run each (about 30 node starts down to about 10).
- test_full_task's wait drains the event loop with setImmediate instead of a 10 ms timer.
- Ran the suite 12 times at once: all passed (before the change too: it never failed here).

**Not verified**: the original failure was not reproduced (its output is gone), so it is not proven this was its cause.
