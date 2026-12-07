# F665 [run] mode preset

- Added `[run] mode` = rapid | careful (default) | production in config.py (MODES, apply_mode); keys set by hand win.
- An old `[run] mode` (removed in 0.32.0) used to be listed as REMOVED; now a value that is not a preset is warned and ignored, so old files still load.
- rapid "done runs affected_tests": `done` already runs `affected_tests` when it is set; rapid cannot invent a command, so it adds nothing there (documented in the key's comment).
- Test: tests/test_config.py test_modes_f665.

**Not verified**: the Settings page offering the three values as a choice (not checked; it shows the comment text).
Next: none
