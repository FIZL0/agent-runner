# B1076: control chat questions come only from the option-tasks file

## Reproduced
On main's code, a new test (`test_no_decide_line_b1076` in tests/test_chat_question.py) failed: a chat reply ending on
`DECIDE: Which build for the phone? [Beta (recommended) / Keep it]` with no option-tasks file still gave a question
("2 FAILED: a DECIDE line alone gives no question / nor bare"). After the fix it passes.

## What changed
- `chat_question.ask` now returns only what `file_asks` reads: the option-tasks files the chat wrote since the person
  last answered. The DECIDE-line reading behind it (`_ends_on`, `restates`, `crossed`, `_about_answers`, `words`,
  `overlap`) is removed.
- `file_asks` (new) reads every option-tasks file of the turn, so several questions still work (ids `uuid`, `uuid#2`);
  a file written again asks once. Each is worded through `ask_of` as its DECIDE item would be, so a `page` in the file,
  or a K id in its question, still frames/links the concept page. A message "About your question … (not my answer)"
  leaves it open unless its words name an option (F430/B1019), and a stopped reply answers nothing.
- `open_asks` and `passed_by` (B965) work on the file questions.
- `control_settled.several_questions`/`to_file` take several questions from the files (`question_line`).
- Harness chats: their tool names are lower case (`write`); `_option_file` now reads those too (before, a harness chat's
  file was never seen).
- `guide_control`: chats are told the file is what asks, for every question (options with no tasks get `[]`).

## Decisions
- `control_verdict`'s "keep a chat whose reply ends on a DECIDE line" stays: it only keeps a chat open while the person
  may still answer, it files nothing; dropping it would close chats that ask with a DECIDE line and a file.
- `ui_model_snapshot`'s `needs_reply` (the chat row's "needs a reply" mark) still notes a DECIDE line: same reason.
- B953 (a quick message crossing a question keeps its card) is dropped with the reply reading; such a question stays
  under Needs you through `passed_by`. Its suite tests/test_chat_question_crossed.py is removed.
- Tests that wrote DECIDE replies now write the option-tasks file the way a chat does (`asks()` helper in
  tests/test_chat_question.py); the fake harness model learnt `write: <path>\n<content>`.

## Not verified
- A real Claude Code control chat writing a file end to end: checked with transcript fixtures and the fake-model harness
  chat (tests/test_web_chats_harness.py), not a live Claude session (it would spend a real chat).

## Spec review
- Fixed: a file written twice in one entry got an id `uuid#2` with no `uuid`; it keeps its first place now (test).
- Fixed: a reply under way to words about the question hid its card; it stays open again (`test_about_live` restored
  on files).
- Kept, as decided above: control_verdict's and needs_reply's DECIDE-line keep (they file nothing), the guide still
  has chats say the question as a DECIDE line for the person reading the chat, B953 dropped. control_ask.py needed no
  change: `explained` only reads the words above a filed question for its context, it finds no question.
