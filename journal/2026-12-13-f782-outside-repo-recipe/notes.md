# F782 — edits outside the repo get a general recipe in the setup doc

- Redone fresh on today's main (wip branches only read for their design, not merged).
- New `agent_runner/outside_repo.py`: `[plan] setup_doc` (default docs/SETUP.md), the brief rule (in every non-concept brief's policies), and `done --outside-repo "<what>"`, which refuses while the setup doc is unchanged on the branch/worktree or its new lines hold a home path, IP, username or hostname. Without the flag `done` prints the question as a reminder.
- docs/SETUP.md: "Edits outside the repo" section with a general example entry.
- Tests: tests/test_outside_repo.py; ran outside_repo, setting_checks, brief, done, control and the prompt_for suites: all pass.

Decision: the "ask" in `done` is a printed question plus an opt-in flag (an unattended `done` cannot answer a prompt).

**Not verified**: monitor names and tokens are caught by common patterns only (DP-/HDMI-…, ghp_/sk-/long hex); others rely on the brief rule. `done` cannot ask interactively (unattended), so the check fires only when the task answers with `--outside-repo`.
