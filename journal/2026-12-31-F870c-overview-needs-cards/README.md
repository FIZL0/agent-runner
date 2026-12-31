# F870c: the Overview's Needs you cards use the shared card layout

- home.py: `ask_items` gives each waiting task's kind and whole question (no bracket/link/asked-time); rows carry it as `items`.
- 050-home.js: `projectNeedCard` draws project · N waiting (· oldest) on top, Snooze as a corner clock icon, the whole
  question full width as a tap target that opens `projectNeedSheet` (popup on the Overview: question, answers held with
  Undo, Open in project, N more). No `items` (a row from an older runner): a plain card with "Open in <project>".
- Test: test_web_home_allprojects covers with options, without, older runner, popup, Undo; ask_items python test.
- Look: built a static page of the cards with the real CSS, `run shot --width 390`: no overflow. First shot showed the
  name glued to "· 2 waiting" (flex ate the space); fixed by dropping flex on the top line.

Decision: the popup's answers are Home's own (`plan confirm` via the answer action), not the project's full need popup,
since the Overview has no snapshot of other projects' items.

**Not verified**: the live Overview against real runners in a browser (screenshot was a static assembly of the markup
and CSS); the clock icon in the real page (stubbed in the test).
