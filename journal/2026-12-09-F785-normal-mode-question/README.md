# F785 first-run mode question offers normal

Redone fresh on main (wip branches ignored, as told). walk.modes() adds Normal after Rapid when the page list (084-walk.logic.js, not in my files) lacks it; ask_mode picks config.DEFAULT_MODE (normal) on Enter and with no terminal. tests/test_walk.py: four modes, Enter keeps normal, no terminal writes normal.

**Not verified**
- the run app page walk list still shows three modes (its file is outside this task); not changed.
