# F880 missed decision cards

- `control_ask.missed_ask`: when a chat's last turn stored no question (no `plan ask`, no option-tasks file) and
  `asks_of` gives no card, a card is made from its words: a DECIDE line's bracket options, else Yes / No; a plain
  last-sentence question with no DECIDE line gets Yes / No. Logged once per question. Hooked into
  `chat_question.file_asks`'s B1157 fallback.
- Decision: Yes / No only fits yes/no questions, so a which/what/how question or an "A or B?" one with no bracket
  gets no buttons (Needs you's bare list still shows a DECIDE one). Two older tests that said a plain
  question is never a card were changed to the F880 behaviour.
- `plan ask … --host NAME [--project DIR]` (`control_ask.remote_ask`): runs `plan ask` in that machine's project
  over ssh (`./run` there, else `agent-runner`); NAME is a project in the hosts list, else an ssh host with --project.
- Tests: tests/test_control_ask_missed.py; chat_question suites pass.

**Not verified**: a real ssh `plan ask --host` against another machine (no second runner reachable to store
into in this task; the ssh command is checked by a fake runner in the test).
