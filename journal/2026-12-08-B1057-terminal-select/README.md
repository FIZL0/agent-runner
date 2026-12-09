# B1057: selecting words in the session the same at the live end and scrolled back

Cause (read in the code, then shown by a test): scrolled back, the session view is #feedpast, a page element, and a
mouse drag makes the browser's own selection. At the live end #feedpast is see-through and lets the mouse through to
the session's frame (ttyd/xterm.js), which draws its own selection: another colour, it stops at the screen, Ctrl+C goes
through its own copy path (B845), a double click is xterm's.

Fix: the frame (session_frame.py) now holds a plain left press; a drag past 4px is handed to the page (feedPick in the new
part page/093-history-pick.js), which draws the history over the session (pastArm; it is the session to the pixel at
its end) and selects the words between the two points with the browser's selection. A click is replayed to the
terminal, a double/triple click selects a word/line in the history, Ctrl+C/Cmd+C copies the page's words (no
interrupt), a press lets them go. Where the history cannot stand in (pastMay false: a menu, a question, a full-screen
CLI) or no words are under the press, the terminal selects as before.

The brief named 200-history-view.js and web_page.html; neither is where the session view lives (that is the History
tab and the shell), so they are untouched.

Reproduced: tests/test_web_history_pick.py against main's session_frame.py: 14 FAIL (the drag never reaches the page);
with the fix, all pass.
Real chromium check (/tmp page with the same overlay): caretPositionFromPoint finds BODY while the overlay has
pointer-events:none, the text node with it set to auto (why pastSpot sets it for the lookup); Selection.modify word pick
gives "world".

**Not verified**
- A drag in a real live session in a desktop browser (needs a running agent session in the run app with a mouse; the
  node tests stub the frame and the page). Text copy to the system clipboard through the frame's execCommand path is
  covered only by the stub, as B845's is.
