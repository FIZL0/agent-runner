# F800 landing copes with a dirty main checkout

- land(): when every uncommitted file in the main checkout is a plan file (under the plan dir), it commits them
  (`plan: commit the plan edits …`) before merging. Only when the landing dir is the main checkout.
- Other edits: git already lands when the merge does not touch them; when it does, land() returns EDITED (never
  'conflict', so no repair session) and the notify goes through `edits_held.notify_once`, keyed by the edited
  files: one per stall. loop.py's EDITED wait uses it too and no longer repeats the alarm every REMIND_EVERY;
  `edits_held.stall_over()` resets when the checkout clears.
- Tests: test_merge.py test_dirty_land.

**Not verified**: a live run on sunbird's dirty checkout (needs that project's real stall); covered by the test only.
