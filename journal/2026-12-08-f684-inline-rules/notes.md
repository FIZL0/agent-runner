# F684 inline a small rules file in the brief

- brief.rules_text: when [run] rules names a file under 4 KB (worktree first, else the project root), the brief's `Rules:` carries its text whole, marked with where it ends; a bigger file is still "read X first".
- tests/test_brief.py covers both.
- This repo's AGENTS.md (~2.7 KB) is now inlined.

**Not verified**: none.
