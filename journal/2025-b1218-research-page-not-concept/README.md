# B1218: research findings pages are not concepts

Why B955's check missed it: B955 tested the Needs you sheet (iframe vs 'Its page' link) in
test_web_home.py; it never looked at snapshot `concepts`. The R pages came in via F457's
`page_rows`, which lists every kept /concept/<ID>.html page of an open task, whatever its kind.

Before (main): new test `test_research_page_is_no_concept` in tests/test_concept_pages.py failed:
"FAILED only the real concept is in Concepts" (R147 was listed beside K3).

Fix: `page_rows` skips a non-K task's page when that task has a Needs you item; the page
stays framed on the item. A page with no Needs you item (publish-page report) is still listed (F457).
The old F457 assertion that such a row says `waits` was changed to: it is left out.

After: test_concept_pages, test_web_home, test_ui_model, test_option_tasks, test_chat_question pass.

**Not verified**: the live iFizBox run page by eye (the model test covers the same path).
