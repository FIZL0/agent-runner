# B1044b: a DECIDE's option letters stay as written

- Reproduced: new test_own_letters in tests/test_web_question_chat.py failed on main ('B: blue… (recommended) / A / C / D' came out B, A, C, D, so card rows lettered by position read A=B…).
- Fix: need_detail._options keeps options in their own letter order when every option is labelled with a letter and the labels are exactly A, B, C… (bare 'A' or 'A: …', 'A. …', 'A) …', 'A - …'); the recommended one keeps its rec flag (★). Others: recommended first, as before.
- Test passes after the fix; related suites (need, chat_question, ui_model_chat, web_question) pass.

**Not verified**: the card screenshot by eye; the rows are drawn by position from the options order, which the test covers.
