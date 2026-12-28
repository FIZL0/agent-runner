# T238: loop tests and the machine-budget folder

Found the fix already on main: B1252 (555db2f9b) sets XDG_CACHE_HOME to a temp folder in tests/_check.py, and machine_budget.budget_dir() reads it at call time. Suites not importing _check that touch machine_budget (test_machine_budget) pass their own temp dir. Added a guard check in tests/test_loop.py so it cannot regress; test_loop passes.

**Not verified**: none.
