# B1030 a chat DECIDE naming a concept but asking its own question keeps its card

- Reproduced: new test test_concept_other_question_b1030 failed on main (the K45 extras question was dropped from chat_needs).
- Fix: option_tasks.concept_pick(options) is true only when every option restates a concept pick (A, Option B, Yes/No, approve) or there are none. chat_question.about_concept folds only then; concept_asks files such a question as its own item instead of noting it on the concept's build item.
- After: the test passes; option_tasks and control_ask_option_tasks suites still pass.

**Not verified**: the live control 177 card in the run app (the test feeds the same question through chat_needs).
