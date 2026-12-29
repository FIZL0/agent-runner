# B1283: a queued message shows twice

The queued bubble (feedQueuedHTML, B1211) only left once sentStep found the words as a 'you' entry in the chat's
feed. The session's own word on its queue (the live reading's `queued`, from Claude Code's queue-operation entries
or the harness record) already says when it took the message, but the bubble ignored it, so it stayed under the
transcript line while the session said Working.

Before (main's code, node on 098-chatqueued.logic.js): feedQueuedHTML(two sent, [], works, left=0) still gave both
"Queued" bubbles -> the check fails on main.
After: left=0 gives '' ; left=1 keeps only the newest. Test added in tests/test_web_chats_harness.py (test_queued_bubble);
suite passes.

Fix: feedQueuedHTML takes `left` (queued count read after the last send, queuedLeft); shows only the newest `left`
of the pending ones, none at 0. Outbox (still sending) texts always show. Unknown reading: unchanged behaviour.

Tried: looked for a feed/timestamp mismatch in sentLeft (queued_command attachments, pasted_content tags): parsing
looked right; did not find a separate cause there, so the fix leans on the session's queue count as the brief says
("or the session starts on it").

**Not verified**: the live page with a real busy session (no live chat run here); the logic is checked by the unit test.
