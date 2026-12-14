# F789 Needs you folds render markdown

askFold (070-plan.js) now renders got.text with md() instead of taskParas paragraphs; all askFold folds share it.
New tests/test_page_js.py runs md+askFold in node and checks bold, code, list, escaping.
Note: taskParas also split on ' | ' and ' — '; md() does not, so such one-line text stays one paragraph.

**Not verified**: no screenshot of a live blocked item (the node test covers the HTML).
