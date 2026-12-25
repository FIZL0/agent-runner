# B1216
Before (main): spare_prompt.PROMPT told the task to publish-page its findings -> `'publish-page' in PROMPT` printed True; publish-page makes a concept page, so Needs you drew an embed card.
F605 only restyled concept cards; its check never covered a (spare) proposal, which should not be a concept at all.
Fix: brief now forbids publish-page and puts the markdown in the ask file summary. Test added in test_spare_prompt.py.
**Not verified**: inline markdown rendering of an ask summary on the iPhone run app (no device); the card's summary renderer may not render headings/lists.
