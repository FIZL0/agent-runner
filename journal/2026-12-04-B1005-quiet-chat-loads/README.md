# B1005: a quiet chat's messages never load

Cause: a chat closed for being idle (F598/B859) rests in Quiet. Closing it removes `controlN.pid`, the only place
`ui_model_chat.session_sid` read a chat's session id from; the id stays in `controlN.sid` (B121). So the feed of a
quiet chat found no transcript (`ok: False`, no entries) and the chat view's stand-in kept saying "Loading…".
On this machine 151 chats have a `.sid` and only 2 a `.pid`.

Fix: `session_sid` falls back to `controlN.sid` when there is no pid file (or no id in it).

Check: `test_quiet_chat_feed_b1005` in tests/test_web_chats_list.py. Failed on main's code (before.txt: 3 checks
failed), passes after the fix (after.txt).

Next: none.

**Not verified**: the page in a browser with a real quiet chat (no run app with closed chats served from this
worktree; the server-side feed is what the test checks). Other `session_sid` callers (session link, harness model)
now also see a closed chat's id, which is what they want for it.
