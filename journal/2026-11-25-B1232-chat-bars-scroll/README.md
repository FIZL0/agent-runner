# B1232 test_web_chat_bars_scroll fails on main

**Before (main 15418efd4):** `python3 tests/test_web_chat_bars_scroll.py` FAIL "reading back up, the bars go away" (slim False),
"the top bar is off the screen" (top 60), "and the message box with it".

**Cause:** traced with probes (later removed) on scrollLines in the lab page. A drag up scrolls the terminal by 1 line → feedSee sees
"left the end" → feedSlim(true) → wholeKeep (B1219's repair merge, 1f708a3ec/a2fe5c412) scrolls the terminal down by
the lines the frame moved, clamped to `baseY-viewportY`, so the terminal lands at its end again → feedSee "ended" →
feedSlim(false). Each step of the drag looped like this, so the chat never left its end. That is a code bug, not the date.

**Fix:** wholeKeep clamps to `baseY-viewportY-1` (as wholeSinkMore already does), so keeping the lines in place never takes
the terminal back to its end.

**After:** the same suite passes; test_web_chat_see_through, test_web_chats_scroll and test_web_question_low pass too.

**Why B1183 missed it:** B1183 fixed a different suite (test_windows_posix_scan); its check never ran this one. This suite broke later,
when B1219's repair merge put wholeKeep back in.

**Not verified:** a real phone (only headless Chromium with touch emulation at 390px was tried).
