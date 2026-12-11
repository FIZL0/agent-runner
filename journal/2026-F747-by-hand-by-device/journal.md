# F747: by-hand list: run what can run here, group the rest by device

- outcome.py: `tool_for` / `tool_refusal`: a --by person|device check naming a configured [run.tools] entry (its name, name without trailing digits, or label) makes `done` refuse, naming the tool, unless the check says what was tried there. Wired in done_refusals.outcome_refusal (not on --blocked).
- `device_of` / `hand_groups` / `hand_hint`: by-hand checks grouped under a heading (the tool's label, a device kind like iPhone/Android phone/TV, else Anywhere). The closed card's Needs you line is the hint ("3 checks to try by hand: 1 on iPhone 15 Pro, 2 anywhere"); the open card's checks list carries the headings as lines, and 'groups' structured; `detail` indents under headings.
- tests/test_outcome_triage.py test_by_device; tests/test_task_outcome.py expectations updated for the new text.
- Filed F749: the page shows the headings as numbered steps (the open card renders steps as an <ol>); proper headings need a page change outside this task's files.

**Not verified**: a screenshot of the opened card on the run page: the page renders the heading lines inside the numbered step list (read from 010-plan.logic.js), filed as F749 rather than checked by eye.
