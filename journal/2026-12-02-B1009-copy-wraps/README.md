# B1009 copy keeps soft wraps

Reproduced: tests/test_feed_copy_wrap.py on main's code gave `'$ ./run --mod\n~/starter-mod/starter --play\nnext line'`:
the chat's Text sheet (feedText in 090-chats.js) read the screen row by row and joined every row with a newline, ignoring
xterm's `isWrapped`. Fixed: a wrapped row is appended to its line (and the row before it is read untrimmed, so a space at
the wrap edge stays). Same test passes after. Review fixes: a line wrapped in from above the screen is read from its start;
the fake now honours trim, and a test checks reply code blocks (md keeps fence text as written, `pre` shows no wraps).

Checked the other copy paths: chat reply `pre` uses `white-space:pre` (no wraps, no copy button exists on them); the
Tools terminal Copy uses the browser selection or xterm's `getSelection()`, which already joins wrapped rows; step Copy
copies `textContent` (no display wraps). No change there.

**Not verified**: a real paste from a phone of a wrapped command in a live session (the test fakes xterm's buffer API).
Text the agent CLI itself breaks with real newlines (its own word wrap) still copies as several lines: that is not a
display wrap the page can see.
Next: if the person still sees splits, they come from the agent CLI's own wrapping.
