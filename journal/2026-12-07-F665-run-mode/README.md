# F665 [run] mode preset

- Added `[run] mode` = rapid | careful (default) | production in config.py (MODES, apply_mode); keys set by hand win.
- An old `[run] mode` (removed in 0.32.0) used to be listed as REMOVED; now a value that is not a preset is warned and ignored, so old files still load.
- rapid "done runs affected_tests": `done` already runs `affected_tests` when it is set; rapid cannot invent a command, so it adds nothing there (documented in the key's comment).
- Test: tests/test_config.py test_modes_f665.

**Not verified**: the Settings page offering the three values as a choice (not checked; it shows the comment text).
Next: none

Attempt 3 (2026-12-08): the earlier work on wip/F688 was taken over by cherry-pick; its merge failed on tests outside this change. After F681's settings regroup, `run.mode` and `run.main_clean` needed a group and a hint (setting_words.py), else saving any setting failed (list.index). Mode sits in Checks. The F665 commit also carries F688's shared-file lines (config default, REFERENCE, setting words) as the hunks share files.
