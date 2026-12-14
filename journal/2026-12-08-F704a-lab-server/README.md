# F704a: lab server

- `tools/lab.py`: starts the real run page server (`web.serve`) with a snapshot function that returns the fixture,
  so every route and the page itself are the run's own. Adds `/lab` (a frame with phone 390 / tablet 820 / wide 1280
  buttons, kept in localStorage) and `/lab/print` (a print of the page files), by wrapping `Handler.do_GET` in the
  lab process only. A thread looks at the page files every 0.3 s, reloads `W.PAGE_TEXT`/`PAGE_PRINT` when they
  change; the frame polls `/lab/print` every 0.5 s and reloads the page.
- `tools/lab.py --make-fixture` writes `tests/fixtures/lab/busy.json`: the demo project's real snapshot, then 3
  running slots (from its queue), 17 Needs you (copies of the demo's DECIDE, as DECIDE/CONFIRM/BLOCKED), 38 chats
  (12 live, 26 closed), one concept K9, and a matching needs digest. No local paths in it (checked by grep).
- Looked at: `run shot` of `/?t=lab` at 390 and of `/lab` at 1280: the page draws with Running, 18 on Needs you,
  no sideways overflow.
- First test run failed on `report()` needing a list; fixed.

**Not verified**: the reload by hand in a browser after editing a page file (the test fakes the file print
changing and checks /lab/print follows; the frame's JS reload itself is not driven by a browser). Actions (buttons)
in the lab go to the real handlers with no project: they may fail; it is for looking only.
