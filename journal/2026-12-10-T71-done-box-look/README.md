# T71 Look of Work's Done box in a browser (check F739 skipped)

- Took headless chromium shots (`run shot`) of the live run page (it serves code with `histDone` and `sidelanded:1`, so F739 is in it), Work view, 1440px, fresh browser storage (no fold the person set).
- T71-tall.png: the whole Work page with no clicks: the Done box (Done · 74) is **open** by default and shows its 5 rows plus Show all.
- T71-all.png: after Show all, the full list: release rows (Release V80 "Release 0.117.0", V79 "Release 0.116.0") stand among the landed tasks, newest first, with the purple Release badge, like the other rows.
- No sideways overflow at 1280, 1440 or 1920.
- Tried first: a `#work` link (it does not switch views; clicking `[data-view="plan"]` does).
- No code change: the look matches what F739 meant.

**Not verified**: the phone width (390px) and dark mode; F739 changed no CSS, only which rows are in the list and the fold's default, so the look there is the same rows as everywhere else.

- Gate: test_config "status prints the line" failed on main too: C93 moved claude_login_line into watch_usage.py with a module-level `from agent_runner.state import C`, bound to None before init. Fixed by importing C inside the function (as status.py does). test_config and test_fallback pass.
- First fix (import C inside the function) passed test_config but broke test_watch, which patches the module C. Final fix: watch_usage joins state.FAMILY (so `share` sets its C), and test_watch patches watch_usage.C too. test_config, test_watch, test_fallback pass.
