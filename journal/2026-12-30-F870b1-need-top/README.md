# F870b1: Needs you question gets the whole width

- Popup (`needSheet`): the top is now a stack: the kind and age line with the corner icons and Close, then the
  question (h2) at full width, then the job sentence, then the body; the answers stay in the sticky foot as before.
- Card: the padding that kept the whole tap area clear of the corner icons now applies to the kind line only, so the
  question spans the card.
- New `tests/test_web_need_top.py` with B803a's and B808's texts: question width equals the inside width on card and
  popup, Close/icons above the question. `F870B1_SHOTS=<dir>` saves screenshots, light and dark (in this folder).
- Rule added to docs/style/parts.md.
- Slip: one test edit went through a python heredoc instead of the edit tool.

**Not verified**: headless Chromium's --dump-dom run lays the page out about 500px wide even with --window-size=390
(its minimum window); the screenshots are 390px and show the same layout. Not seen on a real phone.
