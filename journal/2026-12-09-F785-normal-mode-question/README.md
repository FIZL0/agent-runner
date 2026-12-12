# F785 first-run mode question offers Normal

- walk.modes() adds Normal (second, after Rapid) when the page's WALK_MODES list lacks it; the page file is not in this task's files.
- ask_mode picks config.DEFAULT_MODE (normal) on Enter and with no terminal; prompt and retry line name the modes from the list.
- tests/test_walk.py: four modes, no terminal writes normal, Enter writes normal. Suite passes.

**Not verified**: the page's own mode offer (084-walk.logic.js) still lists three modes; filed as a follow-up.
