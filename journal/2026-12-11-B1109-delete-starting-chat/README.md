# B1109 delete a chat still starting

- Reproduced: new test `test_stand_delete_b1109` failed on the base (starting rows drew no delete button: `standDel` missing; `standRow` has only the title).
- Fix (040-chats.js): starting rows get a `data-standdel` trash button; `standDrop` drops the '@cid' first message and every message queued to it from the outbox, or for a chat the run already named (S.came) drops its queued messages, its row, and sends delete_chats. A delete while the first message is in flight is remembered (S.standGone) and the chat is ended once the run names it (`standLate`).
- 020-chats.css: one rule so the button shows on touch screens (stand rows have no dots menu).
- Test now passes; full gate run.

**Not verified**: no screenshot of a real starting row (the starting state lasts seconds and needs a live run session to start a chat); the in-flight race path (standLate) is untested by a script.

## Second attempt (2026-12-12)
- The first try (wip/B1109) failed the gate after merge: tests/test_web_chats_sent.py slices side()'s helpers from 040-chats.js up to the "sidebar drawn again" comment, and `standDel` sat below it (ReferenceError). Moved `standDel` above that comment; test_web_chats_sent and test_web_chats_list both pass now.
