# B1289a Concepts row in the sidebar while a concept waits

Before (main): new test `test_concepts_row_b1289a` in tests/test_web_shared.py FAILED on main:
"FAIL Concepts is not always hidden outside Lazyrunner" / "FAIL Concepts hides only with no count"
(152-tabbar.css hid the row always outside Lazyrunner).

Fix: the CSS rule now hides the Concepts row only when it has no count badge (`:not(:has(.n))`); the badge comes from
navBtn's count.concepts (concepts not in History and not building). The phone reaches it through the sidebar drawer
(same `.sidein`). After: all checks in test_web_shared.py pass.

Screenshots at 390 and 1280 px of a fixture with the real rule (/tmp/b1289a.html): the row with 1 shows, the one
with no count is hidden; no overflow.

Note: I added the test with a heredoc python edit by mistake (rules say edit tool); the content is plain.

**Not verified**: the full live run page with a real waiting concept (fixture used the same rule and markup instead).
