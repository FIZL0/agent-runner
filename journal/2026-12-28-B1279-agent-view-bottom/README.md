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
