# F467a: add what checks a look before skipping it

- Brief (RUN_CHECKS in brief.py): when a look cannot be checked, first add/install what checks it in the project, look at the pictures, record the check in the journal; skip only what this machine truly lacks, and say what was tried.
- done: `skipped_check_refusal` refuses a --skipped-check that blames a missing tool or a click (regex) unless it says what was tried (tried/attempted/added/built/ran).
- Tests in tests/test_brief_arrives.py. The earlier wip said the task was missing from the plan; it is there now, so that wip was dropped.
- Failed at first: "installed" counted as tried, so "not installed" got through; removed it.

**Not verified**: the regex is a heuristic; wordings it misses (or wrongly refuses) were not surveyed beyond the test cases.
