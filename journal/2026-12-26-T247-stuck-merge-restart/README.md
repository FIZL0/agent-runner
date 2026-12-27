# T247 check B1266: stuck merge restarts onto upgrade

Added test_stuck_merge_restart_t247 to tests/test_loop.py: a real loop.Run with a merge thread that never ends, code held as upgraded; upgrade_tick waits at 0 and 1x restart_wait, restarts at 2x and logs it. Passes.

**Not verified**
- No real live run with a stuck merge was staged (it needs a queue entry held for hours on a live project); the test drives the real Run object and upgrade_tick instead. No "made no end" line was found in live logs yet.
