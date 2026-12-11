# T60 F685's skipped check: shot of a live chat's Tasks chip

No running harness chat with /live tasks here, so `fixture.js` draws the session chip row with the page's own
logic (`sessionChips`, `chatTaskChip`, all `*.logic.js` joined) and all page CSS, three cases: a busy agent session,
a harness chat (model chip), a whole feed with no model. `run shot` at 390 dark and 1280: `390-dark.png`, `1280.png`.

- 1280: everything on one line, no overflow.
- 390, harness chat: Working, model, Tasks 2 on one line; fits. Chip alone: fine.
- 390, busy agent session (Working, Ask first, 2 shells, 1 agent, Update, Tasks): the row scrolls sideways
  (`.schips` overflow-x:auto, so the page does not overflow), but the Tasks chip sits past the edge, hidden. Filed B1080 (low).

First try ran from the main checkout by mistake (cd); removed the empty build/t60.html it made there.

**Not verified**: a real running harness chat with /live tasks (none running here); the fixture uses the same
functions and CSS, but not sessRow's own wiring around them.
Also fixed in the gate: C93's watch_usage was not in state.FAMILY, so its C stayed None and test_config's 'status prints the line' failed.
