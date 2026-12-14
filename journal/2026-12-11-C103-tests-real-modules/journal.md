# C103
Migrated R.X to real modules via a throwaway script (first owning module in runner.py order), ~52 suites; ran each, passed.
Left on runner as R (setting R.X must reach every module): test_merge, test_stack_new_task, test_plansync, test_runner_files, test_no_claude, and those with names not on modules or no import (test_control, test_done, test_status, test_watch, test_web_*, test_pr_sched, test_runner, etc).

**Not verified**: full gate not run by me beyond changed suites.
