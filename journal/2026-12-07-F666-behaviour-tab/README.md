# F666 Settings: Behaviour section

Built after F665 landed ([run] mode with its presets, in the settings snapshot).

- `agent_runner/page/124-settings-behaviour.js` (new page part; the brief's `page/settings.py` would never be served, the page is joined from numbered JS/CSS parts): `behaviourHTML()` draws the mode picker (Rapid / Careful / Production) and the rows of run.test, affected_tests, test_since, review, review_min_lines, approve, git.push_merge (the key lives in [git]) and models.sizes, each tagged "set by hand" when its source is not the default. `saveMode()` drafts [run] mode on the tab in view and saves at once (like the asked settings' answers).
- `120-settings.js`: Behaviour is the first section of the jump bar; its keys are filtered out of the other groups so no row is drawn twice. `183-click.js`: `[data-setmode]`.
- Decided: a section in the jump bar rather than a third top tab, since the top tabs are which file saves (This machine / This project); a "tab" for content fits the jump bar's sections.
- `tests/test_page_settings.py`: draws Settings in node, checks the section, picker, marks, no duplicates, the drafted save, and that a save writes `mode = "production"` to runner.toml.

Failed first: test stub `card` dropped the data-k attribute; `setField` from the eval scope was not visible in the stub.

Gate failure: tests/test_web_settings_jump.py expected Basics as the first jump pill; updated to Behaviour then Basics. Its SHOW=<png> screenshot (headless chromium, 390px, light) shows the section at the top, no sideways overflow.

**Not verified**: the dark theme by eye (only the light 390px screenshot was looked at; the section uses existing classes and tokens only).
