# B1228: chat could not scroll up after a reply landed

Cause found: pastPill (092-history.js, F573) takes every upward step while the screen shows the agent CLI's jump
pill and sends Ctrl+End. FEED_JUMP/feedJump read the lines just above the prompt; when a reply's own words read as a pill
(or Ctrl+End leaves the pill there), foot.jump stays true, the history can not stand in (pastMay needs !FD.jump),
and every step up was swallowed, Ctrl+End sent again each 1.5 s: stuck for good, as reported.

Fix: once Ctrl+End was sent and the pill is still there after PAST_PILL, steps up are not taken: they scroll the
session as any other. A pill that goes and comes again is handled afresh.

Before (main's code): test_web_live test_stuck_pill_b1228 FAILED "the pill stays after Ctrl+End: later steps up scroll the chat".
After: passes; test_web_history_pill still passes.

Why B1130's check missed it: it scrolled a long chat with no jump pill on screen, so pastPill never took a step.

**Not verified**: the person's phone (iPhone Safari) with a real reply; the exact reply words that read as a pill
are not known, the fix covers any pill that does not go. CONFIRM on the phone left to the person.
