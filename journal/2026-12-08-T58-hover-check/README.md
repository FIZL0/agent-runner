# T58: check F668's hover animation on chat list rows

Did: `hover.mjs` builds a fixture from all of `agent_runner/page/*.css` and three chat rows (markup as in 060-chats.js), starts headless chromium, and drives a real mouse over the first row through the DevTools protocol (Node 26's built-in WebSocket, no deps). It logs computed state and takes frames: `0-idle.png`, `1-40ms.png` (mid-transition: pin opacity .72, delete shifted 2.2px), `2-settled.png`, `3-left.png`; numbers in `log.txt`.

Result: passes. Idle titles take the full row (not cut). On hover the rename, pin and delete buttons fade and slide in from 8px to 0 over a gradient that fades the title's end. On leave they go back.

Tried and failed: `Emulation.setEmulatedMedia` with `hover:hover` did not change `matchMedia('(hover:hover)')` in headless chromium. So the fixture rewrites `(hover:hover)` to `all` and `(hover:none)` to `not all`. Real `:hover` comes from the dispatched mouse move.

Seen: a pinned row's title is cut, with a gap before the pin. That issue is already filed (commit 94450aa6, "Chat list: on a pointer (F668 hover rule) a pinned chat's row ke…"), so it is not filed again.

**Not verified**
- The real run app page with live data (I used a fixture with the same CSS and row markup).
- A desktop browser with a real pointer device: the media query was forced, as explained above.

Also fixed: the gate failed in tests/test_config.py ("status prints the line") on main itself: watch_usage.claude_login_line used `C` imported from state at import time (None) since the C93 split. It now reads state.C when called. test_config passes.
