# T88: screenshot of an opened outcome card with a long report (B1086's skipped check)

Did: `make_fixture.py` writes `fixture.json`, which is the lab's busy fixture with a single OUTCOME need (F696). Its
detail has a long markdown report, rendered with `outcome_report.to_html`/`short` exactly as `outcome.card` does it.
I served it with `tools/lab.py --fixture`, then ran `run shot` with `--click '[data-needopen="F696"]' --wait '.report'`.

Pictures: phone.png (390, light), phone-dark.png (390, dark), desk.png (1280). There is no sideways overflow at
either width.

Result: the report renders as paragraphs, bold headings, bullet and numbered lists, `code` and *slanted* text. A long
unbroken code span wraps (no overflow). It reads well in light and in dark.

Seen, not changed: the sheet's title is the short summary, and the report's first paragraph says the same thing again.
That is by B1086's design (summary, then the whole report), and the check passed. The reply buttons in the pictures
(Spanish…) are left over from the fixture's DECIDE need I copied, and the real card is not affected.

**Not verified**: the screenshots come from the lab's real page fed a fixture, not from a live outcome card on the run
page, because none is waiting there now.
