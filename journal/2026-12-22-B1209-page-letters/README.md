# B1209: decision cards show the concept page's own option letters

- Before (main): new test `test_page_letters_b1209` in tests/test_web_question_chat.py FAILED on main:
  got rows `['A B. Loop', 'B A. Ring', 'C Option C: Dot']`, Go with `A`; wanted `B Loop`, `A Ring`, `C Dot`, Go with `B`.
- Fix: `optLabelAt(name, j)` in 024-questionchat.logic.js reads the letter an option's words carry ('B. Loop',
  'Option C: Dot', bare 'B'), else the positional letter; the chat card rows, Go with, and Needs you's
  optRows/conceptPickHTML (070-plan.js) use it.
- After: same test passes; test_lazy (B979 rows), test_web_concept_pick, test_web_question pass.
- First try broke test_lazy's B979 check (it evals 070's snippet alone): guarded with typeof.

**Not verified**: a `data-option` attribute inside the concept page's HTML is not read; the card only sees the
option names it is given (which carry the page's 'B. Loop' labels). No screenshot of the live card taken; the test
checks the drawn HTML.
