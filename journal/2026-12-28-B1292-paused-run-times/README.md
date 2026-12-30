# B1292: paused run shows slots and gates as paused, minutes frozen

Why B1267 missed it: B1267's tests only covered a merge-queue entry's own `paused` flag (the usage-limits
pause, "Gate paused for limits"); nobody tested the *run* pause (STATE `paused` / `paused_since`), which the
rows never read. Slot minutes in ui_model_snapshot.session_rows likewise used `now` regardless of the pause.

Before (main code): new test `test_paused_frozen_b1292` in tests/test_ui_model.py failed:
`FAIL gate paused, frozen at the pause (+0s)` / `FAIL slot paused, minutes frozen (+3600s)` (words were
'Gate running 15 min', 75 min an hour later).

Fix: merge_queue_rows and session_rows clamp now to paused_since while paused; a running gate says
'Gate paused N min'; slot rows carry `paused`, and the page's slotWord says 'Paused · N min'
(or 'Gate paused · N min' while its gate runs). After: the test passes.

Note: touched agent_runner/ui_model_snapshot.py and page/076-status.js (where slot minutes/words live), not
030-shared.logic.js (mqWords already shows the server's words).

**Not verified**: no screenshot of a live paused run page; the words come from the snapshot covered by the test.
