# B1132: redo F767f (merge queue view) on main

Before (main): `git show main:tests/test_ui_merge_queue.py` fails: the file does not exist, and the run page has no Merge queue section (F767f's code never merged; only its tick and changelog did).

Fix: applied F767f's code diff (`git diff main...b9853bc9b -- agent_runner tests`) on today's main; it applied cleanly (loop.py, merge_run.py, 076-status.js, status.py, ui_model_queue.py, ui_model_snapshot.py, new tests/test_ui_merge_queue.py). The extra files beyond the brief's list are part of the same feature (the loop writes the queue state; the snapshot carries it).

After: test_ui_merge_queue passes; test_status*, test_ui_model*, test_merge_queue*, test_web_status_view, test_control pass. Shots from tools/lab.py with the test's 5-entry fixture, `?t=lab#status`, dark: s390.png and s1280.png show the Merge queue section, no overflow.

**Not verified**: the queue on the live run page (needs the run restarted on this code).
