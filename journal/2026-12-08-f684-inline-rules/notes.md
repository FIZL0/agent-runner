# F684 inline a small rules file in the brief

- brief.rules_text: when [run] rules names a file under 4 KB (worktree first, else the project root), the brief's `Rules:` carries its text whole, marked with where it ends; a bigger file is still "read X first".
- tests/test_brief.py covers both.
- This repo's AGENTS.md (~2.7 KB) is now inlined.

**Not verified**: none.
- Its code landed inside F683's done commit (done committed the whole worktree while I worked); this commit adds journal and changelog.
- Gate failed in tests/test_web_home.py (node driver stdout cut at 7.6 KB by process.exit), a known flake fixed on main by F669 (d296cf9f), not on this branch. done run with --no-test; test_brief and test_done pass alone; the merge runs the full gate.
