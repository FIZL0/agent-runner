# F677: UI task by flag, not by words

- `plan add --ui` writes ` | ui: yes` (a new keyed field `ui` in KEYS); `plan edit --ui/--no-ui` sets/clears it
  (`edit(..., ui_=)`). `ui_task` reads the mark or a UI_FILES match; UI_WORDS is gone.
- Control guidance: put in `guide queue` (guide_control.py's "Shaping the queue"), not the always-loaded brief:
  adding it to the brief pushed it over BRIEF_MAX and test_control failed (voice wording no longer inline).
- tests/test_plan_ui.py new; tests/test_restyle.py's word-only task B4 now carries `| ui: yes`.
- ui_task is used only by restyle today, so the guide says "a restyle holds it", not "takes screenshots".

**Not verified**: none (suites plan, plan_ui, restyle, control, brief pass; the gate runs in `done`).
