# B1321 Chat from Needs you: typing while the session starts keeps the box

## Why B1214's check (and B1219/B1236/B1246's) missed it
B1214 made each redraw of the dock *put back* text and caret on a new textarea. Its Chromium test only read value and
selection, which Chromium restores fine. But every dock redraw still replaced the textarea element. Chat on a Needs you
item opens a stand-in chat (`@cid`), then renames it to the session (`open(name,true)`, a moved render that redraws
the dock), then the session row and first reply redraw it again (the box's "to"/Stop parts change). On WebKit the
keyboard (caret, autocorrect, a word being composed) is tied to the element: a swapped element while typing sends the
caret to the start and scrambles the words. B1219/B1236/B1246 were about scrolling and panels, not this box.

## Before (main's code)
New test `test_start_keeps_box_b1321` (headless Chromium, 390x844): open `@cid1`, type, rename to c7, add the session
row, its first reply, typing between each. On main it FAILED at each step with `same: False` (the box was replaced):
`FAIL B1321: named / session row / first reply: the same box, text exact, caret at its end`.

## Fix
`dockKeep` in 150-shared.js: when the focused box is in the dock and the dock's HTML changed, everything around the
box is replaced but the textarea and its parents stay in the page (their attributes updated). Falls back to a full
redraw when the new dock has no box at the same nesting.

## After
Same test passes; the whole suite test_web_chats_box.py passes (B1214's included).

## WebKit focus order (reasoned)
The box is never removed or focused by script on these redraws now, so WebKit has no new element to put a caret on.
`open(name,true)` skips the touch blur (named). The B1214 restore code stays for the fallback path.

## Not verified
- On a real iPhone (Safari): no phone reachable from this task; the shared iphone15 is iFizBox's test phone driven
  only by its own tools for its app, not this page. Left as a device check.
