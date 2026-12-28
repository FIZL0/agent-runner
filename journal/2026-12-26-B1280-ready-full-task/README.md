# B1280: Full task on a ready item

- Before (main code): new test_ready_text_b1280 FAILED: "a ready item shows its task: got (False, 'ready-F1', None)" — task_text refused 'ready-F1' with "a task id (F83), not ...".
- Fix: task_text maps ready-ID to its task with ready.task_of (as outcomes via outcome.task_of); a bad ready id or unknown id is still refused.
- After: the same test passes.
- Why R135's check missed it: R135 is the iFizBox task whose ready item showed the bug, not an earlier fix here; B1069 only mapped outcome items, and its test never tried a ready- id.

**Not verified**: the run page click on a real ready card (the model call is what the page uses; covered by the test).
