# B902: the slot's name in a Now row's square

Not reproduced on main: BUG4 (0c8d37e1, 2026-11-28) already draws the name in the page's text colour.
Next: if the person still sees a blank square, note the browser (iOS Safari?) and theme on B902.

What I did:
- Built a static page with the run page's whole CSS and two Now rows as `slotRow` draws them
  (`<span class="who">s1</span>`), shot it with `run shot --width 390`, light and dark: s1 and s2 show
  in their squares in both.
- Added `test_slot_name` to tests/test_page_logic.py: the row's markup holds the name, and `.who` is drawn
  with `color:var(--fg)` and `-webkit-text-fill-color:currentColor` (the BUG4 fix), so it does not regress.

reproduced: no

**Not verified**: an iPhone's Safari (the BUG4 fix targets WebKit's button text fill); only headless
chromium was checked here, the phone is a shared tool and this check does not justify taking it.
