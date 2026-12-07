# B1021: an old chat opens still

Next: try it by hand on a phone with a real chat whose session draws (the ttyd frame's own swap from stand-in to terminal was not measured).

## What I did
- Read the open path: open() → loadFeed; the session frame sits above the dock (#dock), placed by feedPlace from the dock's
  height. The dock holds the chips row and, from /live (liveLoad, after the frame's socket opens), the Tasks card (F450),
  which then minimizes itself after TASK_CARD_AUTO (4 s, F584a). Both move the dock's top, so the session above shifts twice.
- Reproduced with a new headless Chromium test, `tests/test_web_chat_still.py`, run as two visits with one browser profile
  (a reload). Before the fix, second visit, dock top: first paint 548, after /live 398, 4.5 s later 486 (two shifts: 150px, 88px).
- Fix (new `agent_runner/page/096-chatstill.js`, three small hooks in `090-chats.js`): the browser keeps per chat the tasks
  its card last showed and whether it had minimized itself (latest 100, localStorage). Opened again, the card is drawn from
  the first paint from that, minimized if it was, with no timer. After: 486, 486, 486.

## Tried that failed
- none. Spec review: fixed that the folded flag never reset (new tasks now show whole first again). Not changed, by reading:
  the model chip (before /live the chips row has the 'Session' chip, the same height, so a label change moves nothing);
  images (a session chat is a terminal, with none); 160-chats.js (keyboard code), 092-history.js (the history overlay is
  see-through at rest and pinned to its end at each draw) and 189-lazy.js hold no part of this shift, so they are untouched.

## Not verified
- A real chat's terminal (ttyd frame) loading: no live session in the headless harness; its stand-in → drawn swap (F206) may still shift if the kept screen differs.
- On a phone by hand: no device used; the test runs at 600×844 with the page's own layout.
- A chat's first-ever open still gets its card when /live answers (nothing is known before): unavoidable without the run sending it in the snapshot.
- The gate's test_web_home.py failed on main too: node's stdout over a pipe was cut at 8 KB by process.exit; it now exits once the write is out.
