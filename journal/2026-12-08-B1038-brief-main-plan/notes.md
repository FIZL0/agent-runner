# B1038: `run plan brief` inside a worktree reads the main plan

Reproduced: a git repo with a worktree made before the task was filed; `run plan brief F9` in the worktree
printed "no task 'F9' in .../w/plan/TODO.md". The runner's own `brief_for` already fell back to the main
plan (B869; a test confirms it for a config rooted at main or the worktree), so the reported failure was the
CLI the agent ran. Fix: `_p_brief` falls back to the main checkout's plan. After: the same command prints the brief.
Test: tests/test_brief_main_plan.py.

Not done here, filed as a follow-up: refusing to start a session with an empty brief, and sparse-checkout
leaving plan/ out of worktrees (bigger, risk for tests/tools that read plan/ in the worktree).

**Not verified**: none.
