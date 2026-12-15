# F804a: lab fixtures for the Review view

Split first: the Tools page's lab part went to F804a1 (064-lab-tools.logic.js, 134-lab-tools.js, hooks in 130/131/132).

- The lab settings helpers (labSnap, labRan, labNo, labKept, labShown) were already on main (F803); nothing to bring.
- Applied from the keep patch: 064-lab-review.logic.js, 135-lab-review.js, the drain hook in 020-live.js; added the
  labReviewShown line to takeSnap in 180-live.js (the patch's selfBusy dialog change was already on main).
- tests/test_web_lab.py: runs 063+064 in node and checks the example changes, their diffs, Approve and answered changes.
  Tried tests/_web.py's logic_js first: 090-live.logic.js sets module.exports with `=`, so an earlier file's exports
  are lost; the test joins the two lab files itself instead.
- Shots of tools/lab.py at /?t=lab#review, 390 and 1280: four example changes, See the code and Approve, no overflow.

- Clicks in headless chromium (run shot --click): See the code at 390 opens the code window with F91's diff; Approve
  at 1280 takes F91 off (Review 3) and shows "Put the examples back".

**Not verified**: none.
