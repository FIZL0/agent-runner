# B1329 Edge swipe opens the side panel on every view; no sideways page scroll

Reproduce: Settings at 390px in headless Chromium with the fake and the real repo's settings did not overflow
(Chromium sizes the boxes narrower than iPhone Safari). So the test makes one row 700px wide, as Safari did, and
scrolls #body sideways. On main (fix files swapped back to `git show main:`), tests/test_web_settings_swipe.py:

    FAIL a too-wide row in Settings does not scroll the main column sideways   (scrollLeft 120)
    FAIL with a too-wide row, an edge swipe at y=300 on Settings opens the sidebar  {"el":"DIV.col","side":true}
    FAIL with a too-wide row, an edge swipe at y=600 on Settings opens the sidebar

Cause: `.body` is `overflow:auto`, so a too-wide child makes the main column itself a sideways scroller; then
`sideways(el)` is true for every touch in it and the drawer swipe never starts (on every view).

Fix: `.col{overflow-x:clip}` (no sideways scroll of the main column), and a touch starting in the left 32px
(`SWIPE_EDGE`) is the drawer's even over a chip row or inner sideways scroller. After: all checks pass, including
an edge swipe with a too-wide row on needs, plan, talk, goals, home, history and Settings, and on the tab row.
test_web_work_swipe.py passes too. Style rule added in docs/style/touch-keys-access.md.

**Not verified**: on a real iPhone (no device here); which Settings box Safari drew too wide is not known.

Reopened after B1333 landed: the fix commit is already on this branch; test_web_settings_swipe.py passes again.
