# F731d branch clean-up
Added agent_runner/branch_cleanup.py: candidates = branches merged into main, or task/* branches whose task is no longer open; never a branch checked out in a worktree. Lists by default; `--yes` deletes. Ran a dry run on the real repo: one merged branch listed.
Not wired into `./run` (cli.py was not in this task's files); run as `python3 -m agent_runner.branch_cleanup`.
**Not verified**: `--yes` deletion on the real repo (not run, to not delete anyone's branches); logic covered by tests only.
