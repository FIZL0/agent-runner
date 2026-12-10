# B1063 Lazyrunner: Work section chips under Find a task

Reproduced: headless shot of the page in lazyrunner at 1280px, Work view (before.png): only Find a task, no section
chips. Cause: 040-plan.css hides `.worksecs>.workjump` at container width >= 760px (every section shows there), and
lazyrunner is a wide-window layout, so the chips never showed.

Fix: 189-lazy.css shows the jump bar in lazyrunner (wide), with a solid background so the list scrolls under it
(after.png). Test `test_work_chips` in tests/test_lazy.py runs the page in Chromium and checks the chips show, sit
under Find a task and have a solid ground. Standard layout unchanged.

**Not verified**: the new test was not run against main's code (the before shot shows the same state); scrolling with
a long list was not captured.
