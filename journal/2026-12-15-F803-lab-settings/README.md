# F803: lab settings (part 1 of the lab patch)

The patch had two parts that do not depend on each other: lab settings and a sidebar change. I split it that way. The sidebar part (030, 040, 050, 065, 085, 152) is filed as F803a.
- Applied the settings hunks with `git apply --include` (063, 120, 122, 123, 180). They applied cleanly.
- Tests pass: test_page_js, page_logic, page_settings, settings_live, web_settings, lab, web_lab, page_only.
- Ran the lab (tools/lab.py) and took a shot of `/?t=lab#settings` at 390 and 1280 widths. The page shows "For this lab only…" and the six lab settings. At 390 the jump chips row runs past the edge, but that row scrolls sideways and already did before this change.

**Not verified**: I did not click Save in the lab to watch the example snapshot redraw, because the shot tool takes one picture and does not interact. The pure logic (labSaved/labShown) has no unit test of its own.

The Save logic checked with node: labSaved keeps slots=5 and releases=false. labShown then adds slots s2 and s3 from the queue and empties releases. The click itself in the browser was not done.
- Session 2: brought the five files over from wip/F803, kept main's newer selfBusy line in 180-live.js; page tests pass again.
