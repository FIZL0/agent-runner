# F885: the slot advice's button, drawn

- device_page.machine_advice(): this machine's advice button from machine_budget's records and live slots, the
  run roots mapped to project keys (so the act reaches Home's /act); a `slots =` line in runner.toml or
  runner.local.toml counts as set by hand (asks first). advice_dir(): Not now's folder, a subfolder of the budget
  folder, because machine_budget.live_counts() removes every *.json in the budget folder (found by the test:
  the first version kept the quiet file there and it vanished).
- vitals.device() carries `advice`; POST /vitals/not-now keeps one quiet a week (peers through /dev/ID/...).
- 052-device.js: devAdviceHTML/devAdviceCard, advUse (asks with a second tap when `ask` is set), advQuiet; drawn
  on the Devices card, the device's page and the Overview's Needs you (the health overview).
- Tests: test_web_device.py (tap posts slots for that project to that device, ask first, Not now), test_device_page.py.
- Files outside the brief's list: vitals.py, device_page.py, 050-home.js (two one-line hooks); ui_model.py was not
  needed: the advice is per machine, so it rides on Home's device answer, not the run snapshot.

**Not verified**: no screenshot of the button on a live Home (needs held-work records on this machine to show);
the Overview's "Nothing needs you." still shows beside an advice card when nothing else waits.
