# B1086: outcome cards render the task's report

Reproduced: new `test_report_markdown` in tests/test_outcome_landed.py failed on main's code (before.txt: the card's
`said` was the whole report on one line with `**`, `- ` and `<details>` raw, no rendered report).

Fix:
- `agent_runner/outcome_report.py` (new): `to_html` (paragraphs, -/1. lists, **bold**, `code`, escaped), `short`
  (first paragraph, plain, cut at 200 chars), `needs_details`.
- `outcome.card`: `said` is the short summary; `report` the rendered whole report when it says more.
  `outcome.said_text` keeps the report's lines.
- `need_detail` passes `report`; the popup (opened by 'Press for details') shows it under "Report".

After: the same test passes (all checks).

**Not verified**: the popup's look with a real report was not screenshotted (no outcome card waits on the live run
page to open; the HTML is checked by the test). The page's existing h3/p/ul styles apply.
