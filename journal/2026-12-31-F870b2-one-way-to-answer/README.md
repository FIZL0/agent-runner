# F870b2 One way to answer

- `needRows()` in 070-plan_need.js: every CONCEPT, DECIDE and CONFIRM with answer acts (no pick sheet, no inputs) goes
  through `conceptPickHTML` (rows + one Go). Before, only DECIDEs whose answers had plus/minus lines did.
- Under Go a quiet row `.optquiet`: Something else (`data-replyopen`, not on a concept), Chat icon, ⋯ (Drop, Open).
- Popup: the reply/note field and Reply button are shown only when the item has no rows, is a concept, was opened by
  Something else (`S.replyOpen`), or the field already holds words (keeps B222a's typed field alive).
- The click for Something else is a document listener in 070-plan_need.js (183-click.js is not on this task's files);
  from a card it opens the popup, then focuses the field.
- Tests: new `test_one_way_to_answer` in tests/test_web_needs.py with B803a's and B808's real texts (headless Chromium):
  rows, one main button, no answer twice, field folded, Something else focuses the field, a typed reply goes.
  Updated old checks in test_web_home.py (F181c buttons, popup order) and test_web_sheet.py (field opened by Something else).
- Seen: B803a's "Drop it" option is already folded into Drop by need_answers, so it shows only in the ⋯ menu.
- Screenshots at 390px dark (card and popup) looked right, no overflow. In the popup the field sits above the rows.

Not verified: on a real phone (only headless Chromium here).

Gate here: test_web_chats_new and test_web_chats_sent fail in the Chats sidebar code from F873 (main), files this task does not touch; test_red_queue failed once in the full run and passed alone.
