# B1094 Chats badge follows Needs you

- Reproduced: new `test_badge_b1094` (tests/test_chat_question_need.py) failed 4 checks on main's code (DECIDE line
  with no file, answered, shelved, plain prose all still set the badge).
- Fix: `chat_state` sets `needs_reply` from `waits_filed` (a filed question of the session still an open, unshelved
  DECIDE item) or `chat_question_need` (its option-tasks question is one of Home's Needs you rows, `chat_needs`, so
  the badge and Home agree, including dropped/tapped/settled). No more reading the last message's words.
- Decision: an option-tasks question not filed yet still sets the badge, because Home's Needs you lists it too
  (F486/B832); the brief asks for the two to agree.
- Updated old expectations in test_ui_model, test_web_chats_answer, test_web_chats_harness that asserted prose/DECIDE-line badges.
- option_tasks.py needed no change.

**Not verified**: the badge on the live page by eye (logic covered by the tests; the page draws `needs_reply` unchanged).
