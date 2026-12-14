# B1151 two question cards from one chat share an answer box and pick hold

- Extended tests/test_web_two_questions.py: type in the second card, pick on both cards.
- Before the fix (main's 050-home.js) it failed: boxes got ['only the second', 'only the second'],
  held got ['held', ''] (second card's pick did nothing).
- Fix: CN.held and the cnsay field keyed by chatNeedKey (chat + question id); Undo and the form carry data-cnid.
- After: test passes; tests/test_chat_question_need.py passes too.

**Not verified**: none (checked in headless Chromium at 390 px).
