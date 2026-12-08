# F704c Lab screenshots

- Added tests/test_lab_shots.py: starts tools/lab.py's server on a free port, takes dark-mode
  `shot` screenshots of the example run at 390 (phone), 820 (tablet) and 1280 (wide), into
  build/lab-shots/ (gitignored); the previous run's image is kept as `<width>-before.png`.
- Ran it: three images written, no sideways overflow; looked at phone.png, it shows the busy run.
- Found: the lab server's goals request throws (S.C is None in web_goal) — filed B1042; the test
  hides that noise and prints only the shot lines.
- The test skips when no chromium is installed.

**Not verified**: none.
