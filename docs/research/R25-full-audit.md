# R25 full audit (partial: run while R26, F575-F578, B918, B925 and others were still open)

Method: size and layout scan, glossary check, grep for markers. Not a line-by-line read of 62k lines.

## Assumptions
- Several modules sit at exactly 1500 lines (control, merge, slots; cmds 1499): a split-at-1500 rule (split_files) is assumed to hold, but the modules are kept at the cap by splitting, not by design. Check that the split points follow areas.
- The audit's own brief assumes "after: all" can be met; the plan always has open or waiting tasks (R20 waits to 2026-12), so it never can. This audit ran earlier.

## Bad calls
- `plan.py` is 3733 lines, 2.5x the cap, and `home.py` 1835, `vitals.py` 1604, `devices.py` 1517. They are the merge-conflict hot spots AGENTS.md says to avoid.
- Task R25 listed `docs/audits/**` as its files, which the research merge does not accept; findings are in `docs/research/` instead.

## Clashing features
- Two near-identical "closed with no code change" messages: `issues.py:203` and `sources_jira.py:200`. They can drift apart.
- Several source modules (issues, sources_jira) each have their own copy of task-closing wording.

## Slop
- Only 3 TODO/FIXME markers in code: little debris.
- `ticket` appears in docs/FACTORY.md, a word GLOSSARY.md says to avoid for Task.
- 266 test files for 190 modules: fine, but the gate's run time grows with them.

## Needs an answer
None that needs a pick sheet; follow-ups are queued instead.
