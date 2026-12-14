# C82 slim runner.py (partial)
Moved internal callers (cli.py, cost.py) off `runner` to control/cmds/state/watch.
Not done: ~435 distinct runner.X names and 94 `R.X = v` monkeypatches across ~100 test files; migrating them
all and dropping the globals copy and _Runner needs a test-by-test pass (state.share must stay for them).
**Not verified**: full gate (run by done).
