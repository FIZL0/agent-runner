# C94 split watch.py
Moved the upgrade block (LATEST … hand_over_run) to watch_upgrade.py and the temp sweeps to watch_temp.py; watch.py re-exports the names.
watch_upgrade has a small state_line that looks watch.state_line up when called (circular import). First try used `import *`, which shadowed state_line and recursed: replaced by explicit names.
test_watch.py patches repointed to watch_upgrade / watch_usage (the claude_login test's C patch was already stale since C93).
Pure move, no logic changes.
**Not verified**: none (full gate run by done).
