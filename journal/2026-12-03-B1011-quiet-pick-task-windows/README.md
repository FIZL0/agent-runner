# B1011 Quiet list: Shift and Ctrl/Cmd+click pick task windows too

Next: try a Shift range over mixed Quiet rows on the live run page, then Delete N, and check the task windows go and the tasks stay.

## What I did
- Reproduced first: the new test `test_quiet_pick_b1011` (tests/test_web_chats_box.py) on the main branch's code failed
  `B1011: the click picks from every Chats row, task windows too` and `B1011: the bulk delete closes the picked task windows`:
  the click handler took only `c<n>` thread ids from `chatNames()`, which leaves out task windows (kept responses,
  `+response:<id>` rows such as F101, outcome-B951).
- New `092-quietpick.logic.js`: `pickRows` (every Chats row but a chat still starting) and `pickSplit` (chats vs task
  windows). In its own file because 090-live.logic.js replaces module.exports, so exports must come after it.
- 183-click.js picks from `pickRows(sideRows())` for any row inside `.crow`; 040-chats.js keeps a picked task window picked
  and marks it `sel`; 060-chats.js finalDelete closes picked task windows with the new `close_responses` action
  (ui_model_chat.py, takes the kept response off the list; the task stays) and deletes the chats as before.
- After: the same test passes, the whole file passes.

## Not verified
- No click-through in a real browser with live task windows (the logic and the action are tested in node/python; the click
  wiring is checked by source only). The Undo bar shows while task windows are still listed; they go once the delete is final.
