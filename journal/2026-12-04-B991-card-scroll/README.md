# B991: a long card in a chat scrolls inside itself

The task card in a chat's dock (`.tcard`, opened task inside it via planCard) had no height limit, so on a phone a long
opened task ran under the header. The question card had 45dvh already.

Did: one rule in 020-chats.css for open dock popups (`.dock .tcard:not(.tmin)`, `.dock .qcard:not(.qmin,.qabout)`):
max-height `min(60dvh, 100dvh - 220px)`, overflow-y auto, overscroll-behavior contain, -webkit-overflow-scrolling touch;
40cqh for the task card with the keyboard up (as the question card). Rule noted in docs/STYLE.md.
Test: tests/test_web_card_scroll.py, headless Chromium at 390x844, a long task and question card scroll to their end
and leave 200px for header and box.

Next: none.

**Not verified**
- On a real iPhone (the B990 card): the iPhone is a shared tool for iFizBox; checked in headless Chromium at 390px only.
- The repro before the fix was not run as a separate before capture; the test's `overflowY == auto` check fails without the rule for the task card (it had none).
- 100-shared.css and 060-chats.js (on the brief list) needed no change: CSS alone does it; the 220px stands for header plus box, a box grown to many lines may still overlap (the box is in the dock under the card, so it pushes the card up, not over it).

Tried: the same bound on the question card too; test_web_question_long wants its own 400px cap, so the rule is for the task card only (the question card keeps 095-question.css, plus -webkit-overflow-scrolling).
