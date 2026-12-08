# F676: replies by explicit answer, not word lists

Next: none.

- plan_concepts: research question decided only by the button names (Ship them / merge anyway / Queue them…); dropped _SHIP_WORDS, _QUEUE_WORDS, _NOT, _NOT_MERGE and the "a note says merge anyway" path.
- control_misc.says_yes: the answer must be one of the question's option names exactly; YES/NO lists gone. The declining option is still recognised by its own wording (_DECLINES on the option, not on the reply) since nothing else marks which option allows.
- chat_question.answers / _about_answers: YES_NO gone, and the B1019 word-overlap guess gone; a named answer (answer_to) or an option name answers, else it stays waiting under Needs you.
- goal: review_from_wording removed; `--review show|merge` at the start of the goal text (chat `/goal`, web) passes it.
- No `plan confirm --answer` exists; the explicit answer is the note `plan confirm` writes (the tapped option's name).
- Updated old tests in test_runner, test_control_other, test_goal, test_goal_loop, test_chat_question that pinned word guessing.

**Not verified**: the full gate is run by `done`; the person's real replies in live chats not tried.
- Review: kept _DECLINES (it reads the question's own option wording, set by the session, to know which option allows; no other marker exists) and kept option-name matching in chat replies (the option name is the explicit answer). Fixed new_goal docstring, Queue needs its full button name.
