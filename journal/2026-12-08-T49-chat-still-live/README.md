# T49: B1021's skipped check, on the live run page with real sessions

Re-opened chats stay still; a chat's first open still shifts (filed B1077).

## What I did
- Wrote `measure.mjs` (node + Chromium DevTools protocol): opens the live run page (this machine's run, real ttyd
  sessions) in headless Chromium with phone emulation (390×844, touch, mobile), calls `open()` on three old chats,
  samples the dock's and the terminal frame's top/height every 50 ms for 9 s, two passes (the second = opening again).
- Pass 2 (opened before): c220 and c218 0 changes; c221 one 23px settle at 52 ms. B1021's fix holds.
- Pass 1 (first open in this browser): the frame slides in from the stand-in to the drawn terminal (moves 45-210px
  over 0.1-0.8 s); on the browser's very first chat the Tasks card stands open, then folds at 4 s, and the session
  moves ~280px with it (B1021's journal named this first-ever case as left over). Filed B1077.
- Screenshots `shot-390-*.png` look right (no overflow, terminal drawn, dock at the bottom).

## Not verified
- A physical phone (real Safari/Chrome touch, network): none on this machine for the run page; phone emulation in
  headless Chromium against the real live run was used instead.
- Desktop width not re-measured: B1021's own test covers 600px.

## Also
- The gate failed on main (test_config "status prints the line"): C93 split watch_usage.py with `from state import C`, bound None at import, so `run status` crashed. Fixed by reading `state.C` at call time.
