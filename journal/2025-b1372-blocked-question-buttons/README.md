# B1372: a blocked question's bracketed options become buttons

Reproduced on main: added a check in tests/test_ui_model_need.py (needs_rows with
`BLOCKED: Should we install them here? [Yes / No / Later]`). On main's code it FAILED:
answers were [Done] and the card said "reply done once it is".

Fix: ui_model_queue.needs_rows parses the bracket for a BLOCKED item whose text is a question
(`?` right before the bracket) with need_detail.decide_options, words the card like a DECIDE's
("reply with your answer"); need_answers takes dict options for BLOCKED too. A button press already
runs `plan confirm ID "<option>"` for BLOCKED. A non-question bracket ("Log in [A / B]") keeps Done
(existing check). After: the same check passes; test_needs, test_need_blocked, test_ui_model_queue,
test_web_needs pass.

**Not verified**: the card in a browser screenshot (the model test covers the buttons the page draws
from `answers`).
