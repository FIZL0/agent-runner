# B1120: concept pick lists show the declared options, not the page's headings

Reproduced on main: a page shaped like iFizBox K20 (h2 "Before and after: Browse > Categories", "All 13, A and B",
"Next to Cydia's own…", "Pick", then two /pick buttons "Use set A (recommended)", "Use set B") gave
`concept_options` = the four headings (run against `git archive main`). After the fix: ["Use set A", "Use set B"].

Did:
- `ui_model_concept`: declared options (<ID>.options.json beside the page copy, written by `pick-links` and by
  `plan concept --options "A|B"`), then the page's own pick buttons; headings only when neither exists. Each knows its letter.
- `web_pick._concept_pick`: a pick link maps its letter to that option and approves with the option's name (no "A:" prefix).
- Concept card (070-plan.js / optRowHTML): a named option has no letter; "Go with <name>". style/parts.md rule added.
- Guide topic says how to declare options. Test: tests/test_concept_options.py; test_web_home F605 checks updated.

Note: I edited two page files and a test with a small python replace script (against the house rule); diff reviewed by hand.

**Not verified**: the look on the person's phone (no screenshot taken of a live concept card; the node-driven
card test covers the markup). The chat question card still shows letters for DECIDE options (not a concept).

## Second attempt
The wip gate failure (tests/test_control.py, control brief over 9,500 chars) also fails on main's
code (checked in a detached worktree of main): not caused by this task. Filed B1121 (critical).
Shortened this task's concept-guide line anyway. Waits on B1121 to land before merging.
