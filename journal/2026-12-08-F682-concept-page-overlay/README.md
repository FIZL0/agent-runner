# F682 concept full page as an overlay

- 140-plan.js: .cfpage now holds a .cfback backdrop (data-framepageclose, so a click there runs the X's close)
  and a .cfbox inset frame with the iframe, Download, Open in claude.ai and X. Esc closes it too (there was no Esc
  before, though the brief said "keep"; added, capture phase, after a sheet's own Esc).
- web_page.html (shell CSS for .cfpage, not on the files line but where the rules live): inset padding
  (safe areas + 24/12px on a phone, 32px from 700px), --scrim backdrop, --r-l corners, shadow. 070-plan.css:
  Download/claude.ai buttons lose the safe-area offset (the frame already clears it).
- docs/STYLE.md: rule "Full page over the page".
- Test: test_concept_page_overlay_f682 (node: the backdrop click closes and redraws).
- Screenshots of a stand-in page at 390 and 1280 dark: inset frame, dim edges, no overflow.

**Not verified**: the real run page with a live concept frame on a phone (stand-in page only); scroll spot after
close is the X's existing render(true) path, not re-measured.

## After the person's note (it opened only over the lower chat pane)
- Cause: position:fixed inside a pane with a transform/containing block. Fix: .cfpage is now a <dialog> opened with
  showModal() by a MutationObserver (140-plan.js), so it is in the top layer; Esc is the dialog's cancel.
- The first Esc listener (window.addEventListener at load) broke test_web_home's node harness (no window): replaced.
- Checked with a stand-in: dialog inside a transformed half-height chat pane, side list z-index 999: covers all, 1280 and 390.

## Second attempt (re-landing)
The first attempt (wip/F682) failed the gate after merge on an unrelated process-leftover check and also carried B1013 commits. Cherry-picked only the two F682 commits onto main; docs/STYLE.md had been split since, so the rule moved to docs/style/parts.md.
