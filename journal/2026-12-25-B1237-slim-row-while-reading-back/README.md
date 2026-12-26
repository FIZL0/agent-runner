# B1237 Slim row stays while reading back

Why B210a's check missed it: B210a was about Talk's reading stopping on leaving Talk; it never touched the dock's slim row, so its check could not see this.

Before (main code): `python3 tests/test_web_chat_slim_scroll.py` FAIL: feedBars(+40 down, scrolled back) gave slim False (got [False, False, True, False], want [True, False, True, True]); hover hook and history flag absent.

Fix: feedBars(px,o,back) only ends slim on a down scroll when not scrolled back (o.jump or back). History read back (092) passes back=true; reaching the end already brings the dock (feedSee's `ended`, pastLive). A mouse over the slim row (pointerover, mouse only) brings the dock; a tap already did. test_web_live's scroll driver now mirrors the `ended` step.

After: the same suite passes; test_web_live, see_through, slimtap pass.

Second part (last line under the chips at the end) not done: needs a real session to shoot at 390/1280; filed as B1244.

**Not verified**: the feel on a real device/browser (logic tested in node only); the end-gap part (B1244).
