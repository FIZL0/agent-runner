# F814 Lazyrunner: Chats fold on 2, letter keys, most-used order

- Applied the lab patch keep-20261217-142922.patch with `git apply --3way` (clean).
- Found in the headless shot: the first paint drew the Standard sidebar order, since side() ran before uiApply set
  the `lazy` class. Added lazySideRedraw() (189-lazy.js): redraws the sidebar when the Lazyrunner-wide state flips
  (uiApply and window resize across 760px).
- Updated tests/test_lazy.py to the new keys (1-9, 0 All projects, Needs you on 4, letters [C], [A], H).
- Looked at headless shots at 1280 (folded, unfolded) and 390 (Standard drawer layout, as meant).

**Not verified**
- The 390px shot reports a span at 405px: the key bar's text, which ellipsizes ("all…"); it is the bar's line, not
  the sidebar. Not compared against main.
- Keyboard presses (H, 2 twice) were not driven in a browser; only the code paths and the click on the Chats heading.
- Session 2: re-applied the wip diff onto the newer main with git apply -3 (keeps B1176). Updated test_web_chats_new and test_web_shared to the new Chats heading template.
