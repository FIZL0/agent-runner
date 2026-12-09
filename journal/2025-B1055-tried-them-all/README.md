# B1055: 'Tried them all' did nothing

Cause: the page's answer goes through ui_model_actions.answer_argv, which for OUTCOME cards only
acts when outcome.answer_of(said) knows the answer. answer_of knew Fix/Close/Queue/Drop but not
HAND_ANSWER ('Tried them all'), so the tap mapped to no command and was dropped silently.
`run plan confirm outcome-by-hand` bypassed that check, which is why it worked.

Reproduced: new test_by_hand_button in tests/test_task_outcome.py failed on main's code, passes after
adding HAND_ANSWER to answer_of. outcome.close() already clears the landed items so card() is {} after.

**Not verified**: the headless-browser press + reload; the fix is in the server-side dispatch, covered
by the unit test of answer_argv, so I did not build a browser fixture with a by-hand list.
