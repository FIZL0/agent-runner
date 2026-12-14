# B1031: default release brief points every project at agent-runner's docs

Reproduced: a new test (`test_release_brief_names_own_docs`) failed on main's code: `plan add V` in a fresh
non-agent-runner repo wrote "per its versioning rules (agent-runner's: docs/SETUP.md#versions)".

Fix:
- RELEASE_BRIEF now says "per the project's versioning rules (e.g. its README, CHANGELOG.md or AGENTS.md)".
- `release_brief(todo)` appends " Versioning rules: docs/SETUP.md#versions." only when a parent of the task list
  holds `agent_runner/plan.py` and `docs/SETUP.md` (agent-runner itself). Used by `plan add V`, `add_release`,
  `cut_release` and release_moves' `move_next`.
- `default_brief(line)` also knows the old text (OLD_RELEASE_BRIEF), so releases queued before this still count
  as default ones (`waiting_default`, release_moves).
- watch.py:894 left alone: it is a docstring of agent-runner's own `breaking()` about agent-runner's versions,
  never shown to another project.
- After: the same test passes; test_plan's "brief says what a release does" now matches "versioning rules".

**Not verified**: none.
