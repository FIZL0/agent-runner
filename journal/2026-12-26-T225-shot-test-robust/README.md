# T225 make tests/test_shot.py robust

Race found: test_click_wait set `shot.LOAD_WAIT = 2` to make the "no dialog" / "nothing to click" checks quick,
but LOAD_WAIT also bounds the page load, so under load chromium could miss the 2 s load and the error said
"did not load" instead of the expected words. Added `shot.SHOW_WAIT` (element wait only); the test shrinks that.
Also the live-stream check timed itself against wall clock (<60 s, the stream's own length); the stream now stays
open until the server stops, so a finished shot proves it did not wait for the stream; the timing check is gone.

Suite passes alone.

**Not verified**: the failure under the full parallel gate was not reproduced (the original failure output was not available).
