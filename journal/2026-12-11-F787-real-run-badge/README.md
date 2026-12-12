# F787 run badge shows the real state

Added run_say (ui_model_snapshot): snapshot run.say/run.tone; runPill uses them. run.state kept as is since other code matches its words. "Stalled" = no slot working or merging while ready tasks wait and caps do not hold.
Tests: run_say cases + node badge test in test_ui_model.

**Not verified**: the badge look in a browser (text-only change, same pill classes).
