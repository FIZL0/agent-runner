# B1252 tests write to real ~/.cache

Obvious: tests/_check.py set XDG_CONFIG_HOME but not XDG_CACHE_HOME, and machine_budget.budget_dir() reads XDG_CACHE_HOME.
Before: budget_dir() under _check = /home/rycs/.cache/agent-runner/machine-budget (fails on main).
After: a temp agent-runner-test-cache-* folder.

**Not verified**: none
