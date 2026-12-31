# B1353: Home Screen icon is the favicon's ring and dot

- Before: new test `test_icon_ring_b1353` (decodes icon-192.png, samples ring/dot/gap points) FAILED on main's
  home_screen.icon(): "FAIL the ring at 0.24,0.50", "FAIL the accent between dot and ring at 0.50,0.32" (the bars).
- Fix: home_screen.icon() now draws web_page.html's favicon mark (open ring, round ends, gap at top, centre dot) in
  the page background colour on the accent, full-bleed, mark over 3/4 of the side; anti-aliased by signed distance.
- After: the same test passes; looked at the 192 PNG: ring + dot as the tab icon. 512 renders in 0.14 s (cached).

**Not verified**: adding to the Home Screen on a real phone (no phone for this project here); the PNG it serves is checked.
