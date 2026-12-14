# C85 split watch.py
Moved the idle stop hook (stop_hook, stop_waiter, full_message, ...) to agent_runner/watch_stop.py; watch re-exports every name. test_runner patched WAITER_POLL on watch, now on watch_stop. Full gate suites passed (test_runner rerun alone after the patch).
Tried: only the stop hook is split. Usage, upgrade, memory/temp share mutable module state that tests patch on watch (e.g. _fetch_login_usage), so moving them would break patches; left as a follow-up.
**Not verified**: none
