# F783 — research tasks land quietly or end on a findings page (#16)

Redone fresh on main (wip branches not reused, as the person said).

- `brief.RESEARCH_PROMPT`: new paragraph — land quietly with follow-ups filed; when a person's pick is needed,
  one findings HTML page, fixes filed `--pri later`, `done --ready … --ready-link`; unpublishable page kept at
  journal/<ID>/findings.html for the control session.
- `plan.KINDS['R']`: the R description says the same in short.
- docs/REFERENCE.md "Research tasks": the rule, and why no new kind (K covers it).
- tests/test_runner.py: a check that the research brief carries the rule.

Tests run: test_runner, test_plan, test_control, test_audit all pass.

**Not verified**: the control session publishing journal/<ID>/findings.html when a task lands is written as a
rule (docs) only; no code makes the control session do it automatically — the issue states it as practice.
