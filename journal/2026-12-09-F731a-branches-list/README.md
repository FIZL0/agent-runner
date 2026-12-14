# F731a branches list

Added agent_runner/branches.py and `./run branches [--json]` (one line in cli.py COMMANDS, needed to make the command exist).
Owner: a worktree on the branch -> that session (slot N or its folder); else task/wip/pr/leftover -> its task; else the last committer (person). lane/* is shown as kind "lane" ahead of F731b, which defines lanes.
Failed first: main() hit state.C None; now calls state.init().
Checked: tests/test_branches.py (pure rows + a temp git repo), and `./run branches` on this repo.

**Not verified**: none.
