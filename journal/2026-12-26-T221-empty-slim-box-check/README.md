# T221: the empty-slim-box check T202 skipped (iOS simulator)

Ran on omarchy-desktop's iOS simulator through iFizBox `tools/ui-sim.sh` (iPhone 18 Pro, iOS 27.2
Safari: what that tool offers in place of an iPhone 15 Pro). The simulator was held by another
session (lumen-B93) for about 25 minutes; I polled `ui-sim.sh lock` until it was free.

How the box got emptied (what T202 lacked): the tool has no delete key, but Safari's own edit
menu works. Tap at the end of the words to place the caret, tap the caret again (wait ~3 s) for the
menu, tap **Select All**, then **Cut**. The Cut takes a moment to show.

Live run page, chat c285 (where T202 had left "hello typed words" as a draft).

Result: **pass**.
- `t221-s.png`: scrolled up, the slim box is empty and shows only the placeholder "Reply to why did it stall? is".
- `t221-t.png`: right after tapping the empty slim box: it opens out, caret at the start, placeholder alone.
- `t221-u.png`: typed "typed into empty": placeholder gone, words drawn clean.

Seen on the side (not this task):
- Chat c293 (B1246 · mobile chat scroll) would not scroll at all under a swipe; that is the B1246
  bug itself, which was merging at the time.
- Going from c285 to c293 by hash, the box at first still held c285's words. After a reload, c293
  showed its own empty box with its own placeholder. This may be a stale composer on a hash switch;
  I did not look further.

Tried and failed: a long press (swipe in place for 1.2 s) did not open the edit menu; a tap on the
caret did, on the second try.

**Not verified**: not on a real iPhone 15 Pro (the task's own rule: simulator only).
Leftover: the clean-up Cut missed (the attach menu opened), so the draft "typed into empty" stays in
the simulator Safari's local storage for c285; it was never sent and never reaches the server.
