# B1051 Needs you open card: full description, top folds it

- Reproduced with tests/test_web_need_top.py (headless Chromium, 390 and 1280px) on the base: the description under
  the title was muted grey (rgb 115,114,108 vs text 20,20,19), and a tap on the title or meta line did nothing.
- Fix: `.card.needexp .asktop .small` at `var(--fg)`, never clamped; `data-needfold` on the open card's top and meta
  line (only in the in-place card, not the Home sheet); a click there closes it unless on a button/link/input or
  while text is selected. Rule in docs/style/parts.md.
- The '...' cut: no CSS clamp on that line in my fixture (a 450-character title showed whole before the fix too).
  The likely cut is the server's title (short_title at 200 characters, or first sentence), not this page.

**Not verified**: the '...' truncation the person saw could not be reproduced with a fixture; no live OUTCOME item
to look at. The CSS now also forbids any clamp there.
