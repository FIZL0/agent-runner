# B1061 Control chat questions from the option-tasks file

- Reproduced: new test `test_option_file_b1061` (a reply with no DECIDE line + a Write of `.runner/option-tasks/x.json`) failed on main: `Q.ask` returned None, so no Needs you row.
- Fix: `chat_question.file_ask` reads the question and options (recommended first, "(recommended)" stripped) from the option-tasks JSON the chat wrote (Write content, or the file on disk for an Edit) in its last turn, once the turn has ended and until the person speaks. `ask()` prefers it; `chat_needs` (Home's / status Needs you rows with buttons) and the chat's question card get it through `ask`.
- Reply text alone (an inline question with no file) gives none: tested.
- Decision: the old DECIDE-line reading is kept as is, not removed: many other areas (filing, control_verdict, tests across suites) depend on it; removing it is wider than this task's files. control_ask.py needed no change.

**Not verified**: a live iFizBox chat end to end (needs a real control session on the person's run); covered by the unit test of the same transcript shape.
