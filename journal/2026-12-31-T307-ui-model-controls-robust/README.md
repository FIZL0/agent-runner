# T307: make tests/test_ui_model_controls.py robust

The race: the suite's process worked in the real checkout (the gate's folder). Needs you's held-merge cards
(`edits_held.cards`) read `asks.ask_file(..., cfg())`, i.e. the real main checkout's `.runner/asks/`. While the real
run merges, it writes `held_by_edits` ask files there, and each adds a Needs you row, failing
"C35: a Needs you item" in test_row_actions. Also `settled_elsewhere.other_projects` read every real project on
this machine.

Found with a Python audit hook listing files opened outside the temp folder. Reproduced: the old suite run from a
scratch repo holding `.runner/asks/B9.json` with `held_by_edits` fails C35 and F180; the new one passes.
40 parallel runs and a fake 30 s-per-call clock did not reproduce anything else (time is not the race).

Fix (test only): this suite's `fake_run` chdirs into the fake project; its `in_tmp` restores the folder and patches
`other_projects` to `{}`. Filed T308 to do the same in the shared `tests/_ui_model.py` for the other suites.

**Not verified**: the original gate failure's output is gone (no log kept it), so that this was its cause is
inferred from timing (held merges during the gate) and the reproduction, not read.
