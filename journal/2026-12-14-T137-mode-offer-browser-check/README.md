# T137: the page's mode offer looked at in a browser (F785's skipped check)

- `build.js` renders `modeOfferHTML` (065-walk.js) with `WALK_MODES` (084-walk.logic.js) for every mode, with all the
  page's CSS, into `offer.html` (not kept); `run shot … --width 390` took it.
- Seen: four offers in order Rapid, Normal ("for everyday work", "recommends the defaults: nothing to change"),
  Careful, Production; Production's `run.approve` marked "set by hand: stays" (given as hand-set). Overflow: none.
- No code change needed.

**Not verified**: the offer inside the live run page's Behaviour tab after a real mode change (rendered alone with the
page CSS instead); dark theme not shot.
