# B1323: messages queued while a Claude chat works drew badly

Reproduced: a real Claude Code session in tmux (100x40), a long story prompt, two messages typed during the reply.
Claude Code draws them itself above its input (`❯ first queued message` on a grey background, `⎿  Queued · ctrl+x
ctrl+s to send now`, and `Press up to edit queued messages` in the input). The run page also drew its own queued
band (B1211/B1293) over the session: two copies, a light full-width strip with `❯`-led bubbles over the dark terminal.
Other agent CLIs draw no queued block of their own, so they show only the band, which looks fine.

Check (tests/test_web_chats_sent.py `test_claude_queued_b1323`): that Claude screen, scripted through ttyd into the
real run page in headless Chromium at 390 and 1280 (tests/_session_shot.py, given a `pre` hook to queue two sent
messages), plus a logic case.
- Before (main's page code): FAILED "at 1280 no second copy of the queued messages over the session" and "the page
  sees the session drew its own queued messages" (before-1280.png: the band under Claude's own block).
- After: all checks passed (after-1280.png: Claude's two queued messages, in order, above the dock, once).

Fix: feedFoot gets `queued` (feedOwnQueued: the screen shows `⎿  Queued` or the "Press up to edit queued messages"
hint); feedQueued draws no queued band then (put-back words still show).

Also: tests/_session_shot.py's snapshot() crashed (`state.C` None in prune_notes), so test_web_session_shot.py
failed on main; the harness now skips that tidy-up.

Second session: the first attempt failed merged with newer main; re-applied the fix commit on current main
(prune_notes had moved to control_cache.py, its guard commit dropped; the harness's stub still covers it), and
test_web_chats_sent.py and test_web_session_shot.py pass.

Failed tries: a first scripted busy screen without Claude's own queued lines showed a clean band, i.e. no bug: the
bug needs Claude's own block.

**Not verified**: the fix on the person's live run page with a real Claude chat (checked with the captured real
Claude screen replayed, not a live session through the page). At 390 the band was already absent on main (the
"esc to interrupt" footer wraps there, so the page did not read the session as working); untouched.
- Merge gate: test_web_shared flagged the word Claude in a page comment; reworded.
