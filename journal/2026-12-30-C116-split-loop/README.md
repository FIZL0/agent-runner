# C116 split loop.py
- Moved Run.fill, Run.say_cap (loop_fill.py) and Run.reap (loop_reap.py) out of loop.py; loop.py rebinds them with `in_loop` so their names still resolve in `loop` (tests patch loop.X directly; plain imports broke test_sched, test_runner, test_no_claude).
- Narrowed B1313 (reap), F863 (fill), F879 (fill) files.
- Mistake: my first edits went into the main checkout and the runner's plan commit swept them into main (f9dd1ee14, a first version with imports, failing tests). I merged main into task/C116 and replaced it with the working version; main is only right once this lands.
- Gate: all suites passed in the worktree.
**Not verified**: tests/test_loop.py was not split (only its stubs list extended).
