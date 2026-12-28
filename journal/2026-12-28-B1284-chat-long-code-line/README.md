# B1284: a long code line in a chat answer (not reproduced, blocked)

The report: a chat answer's long code line (curl/sha256sum) shows cut with a leading … and a scrollbar that can't be
dragged or swiped, and it can't be selected or copied.

## What I did

- Read the code. The chat feed on the run page is the agent CLI's own terminal (ttyd + xterm in an iframe, with
  the touch layer `#feedtouch` in 090-chats.js) and the history view (#feedpast, 021-history.logic.js). Neither
  draws a leading … or a scrollbar for code. `.a pre` in 060-shared.css (the brief's file) is only used by the Talk
  view (080-talk.js); it scrolls sideways (overflow:auto) and the page hides every scrollbar (010-shared.css), so
  it can't be the visible scrollbar the person describes.
- Tried to reproduce it with tests/_session_shot.py (real ttyd, real run page, headless Chromium, 390 px wide),
  with a real Claude Code 2.1.356 session:
  1. a fenced bash block holding a ~200-char curl … | sha256sum -c - line, normal mode: **wrapped over several
     rows, no …, no scrollbar**;
  2. the same with `CLAUDE_CODE_NO_FLICKER=1` (Claude Code's fullscreen view): **wrapped, no …, no scrollbar**
     (screenshot attached to the ask);
  3. one 208-char line with no spaces, fullscreen: **wrapped**.
- Claude Code's binary has names for a sideways-scrolling view (`viewportLeft`, `potentialWrappedCode`,
  `horizontal_scroll`), so the cut line with a scrollbar is likely drawn by Claude Code itself under some setting
  or answer shape I could not hit. No check failed the way the person saw it, so per the bug rules I did not guess
  a fix.

## Not verified

- The bug itself: not reproduced on this machine (three tries above). Needs the person's screenshot or the answer
  text, and where they saw it (run page chat vs Talk, phone or desk, which chat).
