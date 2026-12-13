# F785: first-run mode question offers Normal

Redone fresh on main (wip branches not reused, as the note asked).
- page/084-walk.logic.js WALK_MODES gains Normal ("everyday work", no keys); Careful now reads "tests before each task is done". This list is the one both the terminal question and the page's walk read, so it had to change beside walk.py.
- walk.ask_mode: default pick is config.DEFAULT_MODE (normal); prompt and retry line built from the list.
- test_walk: four modes, no terminal writes normal, Enter keeps Normal.

**Not verified**: the page walk's mode offer not looked at in a browser (same data list, logic unchanged).
