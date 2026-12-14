# T47: run B1057's skipped check (drag and Ctrl+C in a real live session, desktop browser)

What I did: drove headless chromium (1280x900) over CDP (node's built-in WebSocket; scripts in `cdp/`) against the
live run app on this machine (.runner/web.url), opened the chat "how come this run is" (c216, a live copilot session),
dragged with the mouse across a line of its words, pressed Ctrl+C, then read the system clipboard
(Browser.grantPermissions clipboardReadWrite + navigator.clipboard.readText).

Result at the live end:
- the drag selected "hat screenshot is the vimcord run. Pausing there " (highlight in `live-drag.png`);
- Ctrl+C put exactly those words on the clipboard (it held 'BEFORE' first), the selection then cleared, the key was
  eaten (no interrupt reached the session; the chat stayed as it was).

What could not be reached: B1057's page-side pick (feedPick, the history drawn over the session). On every live
session here (5 chats and my own task slot s1) `pastMay()` is false because `FD.whole` is true: the sessions run in
the harness view, whose prompt `feedFoot` does not find, so the page shows the terminal whole and the terminal does
the selecting, by design. c216 also had no scroll-back (viewportY = baseY = 0), so "scrolled back into history" did
not exist to compare against.

Tried and dropped: a drag on my own running task session (s1) for Ctrl+C: a missed copy would interrupt this
session, so only its state was read.

**Not verified**
- Drag/Ctrl+C through the history overlay (scrolled back, or a Claude Code TUI session where pastMay is true): no such
  session runs on this machine now; needs a Claude Code TUI chat with enough output to scroll back.
- A real headed desktop browser with a physical mouse (headless chromium with CDP mouse events stood in).
