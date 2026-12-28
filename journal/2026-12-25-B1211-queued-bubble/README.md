# B1211: a message sent while a chat works shows queued

A message sent while the chat's session works disappeared from the box and showed nowhere on a Copilot chat.

## Cause (why it is obvious)

`182-send.js` `send()`: with the session shown (`FD.shown`) it draws no pending bubble, only `sendFly()`, and its
comment says "the session draws it itself". The pending bubbles (`sentBubbles`, the outbox's in `020-live.js`) are
drawn only in `#body`, which is hidden while the session frame shows. Claude Code draws its own queued line, but the
harness loop (Copilot and other providers) draws none, and the slim chat view can hide Claude Code's. So on main a
queued message shows nowhere on the page: that line is the bug, with nothing to recreate.

## What I did

- `page/098-chatqueued.logic.js`: `feedQueuedHTML(pending, sending, works)`: each message not taken yet (the page's
  sent list, which `sentStep` empties once the feed has it, plus the outbox's still on their way) as a
  `u pending queued` bubble marked "Queued: it goes in once the session is free", only while the session works.
  (Put in a file of its own: `090-live.logic.js` assigns `module.exports` whole, so an export from `080-chats.logic.js`
  was lost for the tests.)
- `page/090-chats.js` `feedQueued()`: draws them in `#feedqueued` over the session, just above the dock, at each
  `feedSkin`. Once taken, the bubble goes and the session's own drawing shows it as a normal message.
- `090-chats.css`: its place.
- Test: `tests/test_web_chats_harness.py` `test_queued_bubble` (node): queued bubble while working, none once free or taken.

## Not verified

- The look in a real browser on a working Copilot chat: no browser test drives a working session here in reasonable
  time; the logic test checks the bubble, not its place on screen.
