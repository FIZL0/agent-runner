# F785 first-run mode question offers Normal

Fresh on main (wip branches not reused, per the note). Added a "normal" entry to WALK_MODES
(page/084-walk.logic.js, the one list walk.modes() reads; needed though outside --files), and
ask_mode now defaults to config.DEFAULT_MODE (normal) on Enter and with no terminal.
tests/test_walk.py: four modes, Enter keeps Normal, no terminal writes normal. Suite passes.

**Not verified**: the page's walk view with the fourth mode was not screenshotted (list-driven, no layout change).
