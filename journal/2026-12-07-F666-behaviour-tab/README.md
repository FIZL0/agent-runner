# F666 Settings: Behaviour tab (blocked on F665)

Next: once F665 lands ([run] mode in config.py and the settings snapshot), build the tab as a numbered page part (e.g. agent_runner/page/124-settings-behaviour.js; page parts are JS/CSS joined by number, a `page/settings.py` would never be served) and its test tests/test_page_settings.py.

What I found: `[run] mode` is today in config.REMOVED ("a run never starts two tasks on the same files (0.32.0)"), so a picker writing it now is ignored and reported as removed, and the mode is not in the settings snapshot the page draws from. F665 (open) adds the mode and its preset; this task's check ("the picker writes [run] mode") cannot pass before it.

Nothing built.

**Not verified**: none (nothing built).
