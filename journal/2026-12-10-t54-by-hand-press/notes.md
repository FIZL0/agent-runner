# T54: run B1055's skipped check (Tried them all, in a headless browser, then reload)

Ran the check B1055 skipped, and kept it in the gate as tests/test_web_by_hand_press.py: a temporary repo with
one by-hand check on the Try these by hand list, the real run app's server (web.serve with the real snapshot), headless
Chromium driven over DevTools (shot.Tab). It presses the visible 'Tried them all' button, waits for the list to close in
the plan, sees the card leave the page, reloads, and the card stays gone. Result: B1055's fix works; all checks pass.

Tried first, failed: the snapshot showed "Nothing needs you" / crashed because modules imported before `S.init` keep
the old `C` (watch_usage is not in state.FAMILY). Fixed in the test by importing them first, init again, and setting
watch_usage.C.

The server prints a BrokenPipeError traceback from one POST when Chromium closes; harmless, the checks do not depend on it.

**Not verified**: none (the live run page was not pressed on purpose: it would close the person's real list).

The gate then failed on main as it is: `run status` crashed (watch_usage.C None, since C93 moved it out of watch.py
and state.FAMILY did not list it). Added watch_usage to state.FAMILY; test_config passes again.
