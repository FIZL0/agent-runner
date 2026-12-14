# B1077: a chat's first open on a phone still shifts

Fixed the Tasks card fold; the stand-in-to-terminal slide is filed as B1077a.

## What I did
- Reproduced the fold: test_web_chat_still's first-ever visit now checks the dock after the card's 4 s; it failed on
  main's code (`before.txt`: dock moved), passes after (`after.txt`: 398/398/398, and the second visit comes folded, 548).
- Fix (090-chats.js): the card never folds while the chat is open. After TASK_CARD_AUTO it is recorded as folded
  (chatTaskWasSet shown), and the next open (TOPENS, counted in liveFirst) draws it folded from the first paint.
  chatTaskAutoMin (fold-in-view with FD.give compensation) is gone.
- Decision: folding on the next open rather than in view, because any fold in view moves the session; the person can still fold it by hand.

## Tried and failed
- measure.mjs against the live run page (http://omarchy-corsairai:8770/p/agent-runner/, headless chromium, 390): `chats []`,
  the page listed no chats in this browser profile; not pursued further.

## Not verified
- The stand-in -> drawn terminal slide (45-210px): not reproduced here (needs real ttyd sessions; the live measure listed no
  chats), so not fixed: filed B1077a with a harness-first check.
- The live measure after the fix: the live run page serves main's code until this lands.
