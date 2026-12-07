# F683 done --changelog

- `done --changelog "Added: ..."` writes `- <line> (<ID>)` first under `## Unreleased` (makes the section above the newest release when missing; never twice). Skipped with --blocked.
- Brief's finish paragraph and AGENTS.md say to use it and not read CHANGELOG.md; cli usage line shows it.
- tests/test_done.py: test_changelog_f683.

**Not verified**: none.
- Review fixes: no CHANGELOG.md made where none is; line written after done's refusals; prints what it did. Wiring through done main has no test (only changelog_line), noted.
- A failed gate leaves the line written; same text again is not duplicated.
