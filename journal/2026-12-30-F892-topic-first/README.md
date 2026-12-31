# F892 Needs you card: topic before question (K57 option A)

- needTap (010-plan.logic.js) and the sheet head (070-plan_need.js): a DECIDE with a question and its own title shows the title as the heading (`.q` / h2), then the question in bold (`.askq`, new CSS line in 040-plan.css). Other items, and items whose small line is the session/project, unchanged.
- Rule written in docs/style/parts.md (Needs you item).
- Test: test_topic_first_f892 in tests/test_ui_model_need.py; updated the "without a text" expectation in tests/test_needs_explained.py.
- Not taken from the recommendation: B's per-answer explanations and moving the reply box (option A only was approved).

**Not verified**: no screenshot of a live DECIDE card (no DECIDE item on the demo run to point `run shot` at); covered by the markup test only.
