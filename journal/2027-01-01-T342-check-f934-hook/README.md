# T342: check the F934 guard hook is installed after a live push

- Main checkout `.git/hooks/pre-commit` exists (mode 755, written Jan 1 07:51) with the F934 marker and the main checkout's path.
- Ran it with AGENT_RUNNER_SLOT set: in the main checkout exit 1 (refused), in this task worktree exit 0.
- Third run "without" the slot variable still refused: this session's environment already sets AGENT_RUNNER_SLOT, so it was not a true no-slot run.

**Not verified**: the hook with no AGENT_RUNNER_SLOT set (my environment has it set); the code reads clearly as exit 0 in that case.
