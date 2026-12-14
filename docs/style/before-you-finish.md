# Style: Before you finish

Part of [the style rules](../STYLE.md).

## Before you finish

1. Phone (390px) and desktop (1280px), light and dark, looked at.
2. Empty, loading, working, failed: each seen.
3. Reduced motion on: everything still works.
4. Scroll half way down, wait for a refresh: nothing moved.
5. A chat or slot with a real session: phone (390px) and desktop, both themes, and a refresh leaves its frame as it was. Scrolling up takes the chips and top bar away over the text and shrinks the box to the slim message box, and scrolling down brings them back; no line moves when they go or come back. A drag or a wheel up opens the history over the screen, and back at its end the live session shows in the same frame, with no line moved. A switch between chats shows the kept last screen at once, with no blank frame and no move.
6. A changed motion is watched as a recording or frame strip at 390px, not only stills.
7. `python3 tests/test_web_<area>.py` for each area the change touched (all of `tests/test_web_*.py` for a shared one).

