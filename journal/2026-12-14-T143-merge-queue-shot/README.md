# T143 screenshot of Running now with a live merge queue (B1156's skipped check)

How: `python3 tests/test_ui_merge_queue.py --fixture /tmp/t143/mq.json` (lab busy snapshot + 5-entry queue), then
added `merging` rows for B1, F2, F3 (first with a bare-number step '3') in a tmp copy, served it with
`tools/lab.py --fixture`, and shot `/?t=lab#status` and `/?t=lab#plan` at 390 and 1280 with `run shot`.
(Clicking `[data-view=...]` with `--click` found nothing; the `#view` hash works.)

Found: Running now's Merge queue section reads right (place, gate state). Work's Running card showed the merge rows
as "1", "2" with no dot: `ms.map(mergeRow)` passed map's index as mergeRow's `word`. Fixed in 145-work.js
(`m=>mergeRow(m)`); now each reads "Merge queue #2 · gate running 4 min". Regression check in test_tried_why.

Overflow: none at 390 or 1280.

**Not verified**: a real run's live queue (fixture-fed lab only).
