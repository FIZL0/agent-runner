# B1131: decision card scrolls sideways on a phone

- New test `tests/test_web_question_side.py`: the real page at a 390px window in headless Chromium, a chat's question card with buttons and a concept link (page), a plain link, a framed concept page, and plain. It checks no element in the card scrolls sideways, no part reaches past the card's inner edge (even a fraction of a px), and the card's overflow-x.
- On main: no content overflow found in any case (0px, also sub-pixel). So the "few px too wide" theory did not hold in Chromium. What does hold: `.qcard` has `overflow-y:auto`, which makes its `overflow-x` compute to `auto` too, so the card is a sideways scroller a finger can pan/bounce (iOS rubber-band) — the jitter seen while scrolling. Cards in the swipe row already had `overflow-x:hidden`; the single card did not.
- Before (main CSS): the overflow-x check FAILED for all 4 cards (`auto`). After the fix (`overflow-x:hidden` on `.qcard`): all checks pass; test_web_question_long and _row pass too.

**Not verified**: the real jitter on the person's phone (touch scrolling, iOS bounce) — headless Chromium here has no touch scrolling; left for the person to try on their phone.
