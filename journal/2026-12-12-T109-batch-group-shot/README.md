# T109: check the batch group with a fixture screenshot

Instead of waiting for a live batch merge (none formed in many hours, see T107/T108), `tests/test_web_status_view.py`
gains `test_batch_shot`: it puts a batch (T1, T2, T3 merging together, F5 waiting on it, F7 alone) into the lab's example
snapshot, serves the real page with `tools/lab.py`, and screenshots `#status` at 390 and 1280 (dark) into
`build/status-batch-shots/`, checking for sideways overflow. Skips with no chromium.

Looked at 390.png: "Finishing up" shows F7 alone, then a framed box "Merging together · one gate run · 3 tasks" with
T1-T3 each "Merging", then F5 "Waits for the merge above" after the frame. No overflow.

Failed first: the lab server reads the project's notes and the cwd's project was the deleted tmp of an earlier test;
fixed by making a fresh `fake_repo(tmp)` in the test.

**Not verified**: a real live batch merge on the served run page (this check replaces it, by the task's own text).
