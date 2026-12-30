# F883 loop logo on the run page

- LOGO() (010-shared.js) and brand() (050-home.js) drew the project's first letter on an accent tile; both now draw the loop mark (docs/img/icon/loop.svg) inline, in `currentColor` = var(--accent), so it follows the theme. The favicon already was the loop (web_page.html), left alone.
- Greeting, sidebar top, chat lead and "working" marks all use LOGO, so they all show the loop.
- Screenshots of the built page (`run shot`): 390 light and 1280 dark, logo crisp, no overflow.
- tests/test_web_shared.py passes (updated the brand string it looks for).

**Not verified**: tests/test_web_home.py fails in test_sheet_frame_b955 with `state.C` None in prune_notes (control_misc.py), unrelated to these files; left to the gate.
