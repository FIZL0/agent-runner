# B1129: an answer ending on two questions shows one card under Needs you

- Read chat c254's real transcript (.runner/harness-sessions/215d86f2….jsonl, cut at line 97, the answer that wrote
  dead-tailscale.json and k54-close.json): `chat_question.file_asks` reads both questions (empty task lists are fine,
  `_file_question` parses them). `session_now.live` (`open_asks`) reads them too, so the in-chat card data is there.
- Cause: the snapshot's `chat_state` kept only `chat_question.ask(rows)`, the last question, so `chat_needs` (Home's
  Needs you rows for chat questions; filing a chat's question as a plan item was removed in C84) gave one row, never two.
- Before (main): new test `test_two_at_once_b1129` in tests/test_chat_question.py FAILED:
  got [('c7', 'u1#2', 'close K54…')] want both ('c7','u1',…) and ('c7','u1#2',…).
- Fix: `chat_state` keeps every `file_asks` question as 'questions' (and the last as 'question', as before);
  `chat_needs` makes a row of each. After: the same test passes; test_chat_question_need, test_chat_settled,
  test_settled_elsewhere, test_ui_model pass.

**Not verified**: why the in-chat question card did not show at all in c254 (not even the last question): on that
transcript `open_asks` gives the questions, so the page part (outside this task's files) or the harness chat's
live state then is the suspect; I could not recreate that moment's page. Filed nothing; the person's 'still broken'
on the chat card would bring it back.

## Retry (after B1148, 2026-12-13)
- Reapplied wip/B1129-2's code and test on today's main (no CHANGELOG hand edit; done writes it).
- Before: with main's code, `test_two_at_once_b1129` FAILED ("a card for each question, in order"). After: passes.
- Also passed: test_chat_question_need, test_ui_model, test_web_chats_answer, test_web_chats_harness (the B1094 badge
  test that broke the first merge), test_chat_settled, test_settled_elsewhere.
