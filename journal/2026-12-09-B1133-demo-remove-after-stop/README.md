# B1133 demo --remove refuses after a stopped run

Cause: a stopped run hands its page to a page-only process, which writes .runner/page.live and stays up;
demo.busy() counted every *.live marker as a session, so remove said "a session (page) is up", and `stop` had no run to stop.

Before (main): new test test_demo.test_remove_after_stop failed:
  FAIL removed although the page-only process was up
  FAIL it is gone
Fix: busy() skips page.live; remove() ends the page-only process first (end_page_only: terminate, wait up to 10 s).
After: tests/test_demo.py all checks passed.
Fix lives in agent_runner/demo.py (the brief named cmds.py, but the refusal is in demo.py).

**Not verified**: none beyond the test (a real stopped run in /tmp not replayed; the test uses a stand-in process for the page).

Redone 12-13 on current main (wip/B1133 gate failed for Q1/Q3 landing, not this change): same before FAILs on main demo.py, all checks passed with the fix. Also fixed the wip test that had moved test_cli's --help check into the new test.

Session 3 (12-14): brought wip/B1133-2 over onto current main; test alone failed on main demo.py (same two FAILs), all checks passed with demo.py fix.
