# B1210: chat transcript hidden under bands while scrolling

Reproduced on main with the new tests/test_web_chats_scroll.py (lab run page, long chat c2, whole screen, headless
Chromium 700x940, wheel up). On main it FAILED:
  FAIL the lines fill the top, where the top bar was (no empty band)  {'frame': [93, 864], 'bar': 0, 'box': 882, 'first': 105, 'last': 831}
  FAIL and reach down to the slim box (no empty band over it)
Matches the person's screenshot (slim reply row, empty bands at top and over the box).

Cause: not the CSS gradients. A whole screen (no prompt read) had its terminal frame sized to the room between the top
bar and the full dock; when the bars go away (slim) the frame stayed there, leaving empty bands where the bars were.
Fix (090-chats.js): the whole frame is as tall as the room over the slim row (its first rows lie under the opaque top
bar at rest; its last row still sits above the box); when slim it stands on the slim row, with a glide (feedGlide) as
the bars go. CSS files named in the brief needed no change.

After: the same test passes (all checks); screenshots looked at: mid-scroll text fills top and down to the slim box;
back at the end the last line and prompt sit above the reply box.
Also ran: test_web_chat_bars_scroll, test_web_chat_open_still, test_web_chats_box, test_feed, test_whole_write,
test_feed_copy_wrap: all pass.

**Not verified**: a real phone (touch) by hand; the phone path is covered by test_web_chat_bars_scroll in headless
Chromium only. The terminal now has a few more rows (the pty resizes once), not checked against every agent CLI.
