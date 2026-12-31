# B1333

On main (4db62259c) test_control_focus failed "the chat view resumes and pings": FAIL seen before the fix. Cause: chat_focus ping moved to 090-chats_tail.js; the test read only 090-chats.js. Fix: test reads all 090-chats*.js. test_no_claude already passes on current main (fixed by B1256/B1248b repairs).

**Not verified**: none
