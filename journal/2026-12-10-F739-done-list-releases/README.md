# F739 Done list: releases, open by default

- Work's Done list (145-work.js) drew histLanded, which drops past releases (they have their own list in the History view). Added histDone (200-history-view.js): landed rows plus past releases, newest first; Work uses it.
- The Done box on the rail folds under the key `sidelanded`, which was missing from WORK_OPEN, so it started closed. Added it (a fold the person set is still remembered).
- Test: test_done_list_f739 in tests/test_web_history_view.py (node).
- 145-work.js was outside the task's file list; it was the place both changes had to go.

**Not verified**: the look in a browser (no screenshot taken; logic covered by the node test).
