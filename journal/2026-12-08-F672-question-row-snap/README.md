# F672 question row snaps to a whole card

- CSS already had `scroll-snap-type:x mandatory` + `scroll-snap-stop:always`; the midway stops came from places JS sets scrollLeft (a redraw restoring the saved place mid-swipe) and from rows where the snap did not hold.
- Added questionRowSnap: on `scrollend` (or 180ms after the last scroll event, no finger down) the row goes to the nearest card; questionRowKeepSoon now restores to the nearest whole card.
- Answer motion was already there (F601: answered card shrinks into the Tasks card, next slides in on --ease/--dur-slow, calm() = reduced motion skips it); kept as is.
- Browser check added to tests/test_web_question_row.py (its Chromium harness lives there), not test_web_question.py.

**Not verified**: a real finger swipe on a phone (headless Chromium sets scrollLeft partway instead); whether the test fails without the JS fix was not checked (CSS snap may already correct a programmatic scroll).
