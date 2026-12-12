# F779: approving a concept settles the chat's DECIDE about it (issue #11)

Cause: a control session's DECIDE "For the opentennis tournament bracket page, which concept should be built? [A / B / C]"
names its concept by no id, link or whole title, so neither B958 (`settled_question`) nor B1085 (`concept_confirmed`)
could tie it to K8/F38.

Fix: `chat_settled.filed_concept_settled`: a chat's question whose options only restate a concept's pick (A / B / C,
`option_tasks.concept_pick`) is tied to the concepts its own session filed (`control_settled.filed`, kept per session
id by `plan add`). Once every concept that session filed is answered (its build item says approved) or settled since
the question was asked, the question leaves Needs you. `chat_question.chat_needs` calls it beside the B1085 check.
The issue's other idea (`DECIDE[K8]:`) already works: `named()` finds a bare K8 in the question.

Tried and failed: the first test run filed nothing because the test's notes had no `settled/` folder; the test makes it.

Tests: `tests/test_chat_settled.py` (new cases: waits, approved, other session, options of its own); chat_question suites pass.

**Not verified**: against a live control session in the run app (needs a person's approve tap on a real concept); the
logic is the same path as the tested `chat_needs` rows.
