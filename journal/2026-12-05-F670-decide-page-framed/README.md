# F670 Needs you: a DECIDE's options page as the concept strip

Found: the server already gives a DECIDE item whose page publish-page put up a `frame` (decide_frame, F569), and
needCard/needSheet already draw it through conceptQuestionHTML → conceptFrame (strip, maximize, full page with
Download and X). What was left: needBtns still added a plain "Open ↗" external tab beside the strip. It now adds that
only when the item has no frame, so the framed card reads like the concept tile. An item whose page has no local copy
keeps its link (nothing to frame: claude.ai pages can't be framed).

Test: test_decide_page_framed_f670 in tests/test_web_plan.py draws the real needCard pieces in node.

**Not verified**: no screenshot of a live DECIDE with a published page (none in the run's data here); the node test
draws the card's HTML.

Next: none.
