# B1182: a chat DECIDE ending on a bare /concept/K55

Reproduced on main's code (before any fix):
- `python3 tests/test_chat_question.py`: new test_relative_concept_link_b1182 failed: `ask_of` returned None
  (the trailing '/concept/K55' made the bracket malformed, so no options, no card at all).
- `python3 tests/test_web_home.py` (with the Python fix only): FAIL "its link is the run page concept URL"
  (the card got no link: conceptQuestionHTML links only http URLs).

Fix: `chat_question.ask_of` strips trailing '/concept/K…' paths, sets concept + page '/concept/K…' and frames the
run's copy when it has one; 024-questionchat.logic.js `questionPageURL` turns that path into the run page's full
concept address (tq + location). Approval goes through the concept's item via `ask.concept` (questionNeedItem).
140-plan.js needed no change. Both checks pass after.

Not verified: the live run page in a browser (the node render of the card is the check).
