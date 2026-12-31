# T318: check B1299b live, snapshots arriving late

Added `test_live_late` to tests/test_web_run_state.py: the real web server with a slow snapshot maker (0.4 s a build,
state changing each build, TICK patched to 0.3 s), three pollers on /snapshot and one /events stream for 4 s. The
numbered snapshots collected are shuffled (late, out of order) and fed through the page's own snapFeed: it ends on
the newest, never shows an older seq, and the pill agrees with the Run card at every step. Passed.

First try failed: with the real TICK (2 s) and unthrottled polls only 2 distinct seqs came in 5 s; fixed by the TICK
patch and a 0.2 s pause between polls.

**Not verified**: a real browser on a really loaded machine (the page's DOM, not the logic function); the load here
is simulated by a slow maker. The ordering code is the pure logic the page calls, so this covers the decision.
