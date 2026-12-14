# B1014 Work page: a swipe right opens the sidebar again

- `workDrawerSwipe(el,x)` in 145-work.js: on .worksecs/.setsecs the drawer swipe is allowed when it starts in the left 40px or the first chip is marked; 186-swipe.js asks it instead of excluding .worksecs outright.
- The chips' own swipe ignores touches starting in that edge zone, so an edge swipe opens the drawer and moves no chip.
- Test: tests/test_web_work_swipe.py gains the three cases from the brief (headless Chromium, passes).

**Not verified**: on a real phone (no device used; the touch emulation covers it).
