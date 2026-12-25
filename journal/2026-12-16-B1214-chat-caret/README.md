# B1214: chat box keeps caret, selection and text across redraws

- Cause: `render()` (agent_runner/page/150-shared.js) redraws the dock when a reply, question card or session row
  changes, which replaces the textarea. The new box got the *stored draft* (may lag the newest keys, B947-like) and its
  selection was set *before* `focus()`; WebKit (iOS Safari) moves a script-focused textarea's caret to the start.
- Fix: a box drawn again while focused takes the old box's live text, is focused first, then gets the old selection.
- Check: new headless-Chromium test `test_caret_kept_b1214` in tests/test_web_chats_box.py (390 px wide): types, puts
  the caret mid-text, a new reply arrives (loadFeed), forced dock redraws, and a redraw before the input event.
- Before (main's 150-shared.js, same test): FAIL "a redraw before the input event keeps the newest text":
  got {'text': 'hello world', 'at': [4, 4]}, want 'hello world!' — the typed letter is lost on redraw.
- After: all checks passed.

**Not verified**: the caret-to-start itself is WebKit behaviour; Chromium keeps the caret even with the old order, so
the focus-before-selection half is checked only by reasoning. No iOS WebKit here (the iPhone 15 belongs to iFizBox's
tooling, not the run page). Try on a phone: type in a chat, move the caret mid-text, wait for a reply.
