# C96
Migrated R.X in 9 suites to state/brief/slots/loop/merge/control/feed/plat/watch/config. Patches of R.log etc. now set on the module that reads them (merge, loop, slots, state). test_feed no longer asserts runner lacks removed names.

**Not verified**: none (each suite run alone; full gate in done).

Also: the gate failed on main (test_config "status prints the line": watch_usage kept a stale C after C93); added watch_usage to state.FAMILY.
Also patched tests/test_watch.py to mock watch_usage.C (stale after C93).
