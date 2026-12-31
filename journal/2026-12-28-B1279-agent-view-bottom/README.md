# B1279: an agent's view, its last lines under the message box: not reproduced

Blocked: no check here fails the way the person saw it, so no fix was guessed.

## What I did

- Read the person's screenshot (`.runner/uploads/20261228-123029-image.png`, iFizBox's "Prove Apple TV pair and
  install"): the session's lines run on under the chips (Working, Bypass, 1 shell, 2 agents) and the box to the
  window's bottom edge, the dock has no ground (the look of `.pulled` or history 'up', B789), the bars are not slim.
- Wrote a headless probe (chromium over the DevTools port, `agent_runner/shot.py`'s Tab): it opens a session on a live
  run page, wheels up 15 steps, then down step by step, and reads where the last words stand (the terminal buffer, or
  #feedpast's rows while the history is drawn) against the chips, box and dock.
- Ran it on live working agents (openscrap's run, Claude Code working with a background shell, its words
  long) at 1280x800, 390x844 and 2576x1204 (the person's window), and on a chat in this run:
  - at rest and after scrolling back down, every time: the prompt row (foot) stands at the dock's top, the last
    words end above the chips; history 'up' goes back to live at its end (scrollTop 706 = pastEnd 706, then st '').
  - so the check passes on the main branch's code: it did not show the bug.

## Tried, did not reproduce

- This run's own agent slot (my session): no TUI output to read (empty screen), useless as a fixture.
- Width/height of the person's screen: fine.

## What differs from the person's case (guesses, not checked)

- Their agent had "2 agents" (subagents) running; none of the agents here had any. The lines Claude Code draws under
  its prompt for them may make feedFoot misread the prompt, or keep the history from reaching its end.
- Their page was dark; theirs may have been scrolled with a trackpad (many small wheel steps).

## Not verified

- The person's exact state (an agent with subagents running): none such was running on this machine while I worked.

## Second session (reopened by the Needs-you review)

- Read the screenshot again: about 8 blank rows over the session's first words, and its last rows under the box. That
  is the frame placed with its top at the bar while its bottom goes past the box: feedSpot's `rest=min(bar,…)`,
  which happens when FD.short (090-chats.js:354, `foot.end<t.rows-FOOT_ROWS-2`) or FD.top/`.pulled` (off>0) is set.
- Read pastWheel/pastPill/feedShare: a downward wheel gives the frame's pull back first, so `.pulled` alone should
  come back; I found no line that is plainly wrong.
- Candidate (guess, not checked): with "2 agents" Claude Code draws more rows under its prompt's rule, so
  `foot.end<t.rows-8` marks a full screen as short and the frame is top-aligned. Not fixed: no check here fails.
- No session with subagents runs on this machine; the person's run is on another machine.

## Third session: the person's answer

- The person chose "Wait and capture it": no guessed fix. Closing as not reproduced; when it happens again, capture
  (screenshot plus the page's state: scroll position, `.pulled`, rows under the prompt with subagents) and reopen.
