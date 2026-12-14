# B1156 merge-queue tasks mislabeled

Before (main code): new test_merge_queue in tests/test_tried_why.py failed on main:
`5 FAILED: status: in the merge queue, place and gate / status: not stopped with no reason / status: merging without a queue / node runs the page script / page words`
(status_block said "stopped this run (no reason was recorded)" for a task in the merge queue; no page helper for queue words).

Fix:
- tried_why.queue_words: a tried task in the merge queue (or merging) reads "in the merge queue (#N: Gate running 15 min)"; landed tasks are no longer open so nothing shows.
- page: mqWords(snap,id) in 030-shared.logic.js -> "Merge queue #2 · gate running 15 min"; mergeRow shows it instead of "Finishing up", and instead of a bare-number step; Work's Running card heads merge rows "Merge queue · finished, no slot busy".
After: test_tried_why, test_web_status_view, test_web_work, test_web_work_layout, test_restyle, test_status all pass.

Failed attempt: mergeRow calling mqWords directly broke test_web_status_view (its driver loads only 032/076); guarded with typeof.

**Not verified**: no headless screenshot of the Running card with a live merge queue (no running queue fixture handy); the rendering is covered by the logic test and the status view test only. Where the bare number in the step came from was not traced; any all-digit step is replaced.
