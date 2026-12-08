# F702 Needs you: cards open in place (concept K48, option B)

- Removed F692's wide-screen list+detail split (CSS + needSplit's split logic).
- In the Needs you view a tapped card renders as an opened card (`needExpandHTML`: needSheet()'s markup inside the
  card, accent border); the sheet and scrim are hidden there by CSS. Home keeps the sheet.
- Concepts were already framed in the closed card (conceptQuestionHTML, with pick buttons and Full page); the opened
  card keeps them via needSheet's own frame. One-line hook in 070-plan.js `needCard` (outside the listed files, needed).
- Test rewritten: open in place at 390 and 1280, Close folds back, Home still opens the sheet. Passes.

- Review fixes: the body is patched around a field in use (fieldHTML) while a card is open; tests for that and for a
  concept's frame inside the opened card.

**Not verified**
- No screenshot of the opened card was looked at (headless test checks layout numbers only).
- The need sheet still renders hidden behind the opened card (duplicate hidden markup); harmless in the test.
