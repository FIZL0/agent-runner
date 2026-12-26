# T229: rerun test_shot.py under load (check T225 skipped)

- Ran 3 copies of tests/test_shot.py at once, beside tests/test_loop.py and tests/test_done.py, while the machine was at load average ~420 on 32 cores (other slots running).
- All 3 shot runs exited 0. The T225 fix (element wait separate from load wait, no wall-clock check) holds under load.
- One mistake: I also named tests/test_web.py, which does not exist (exit 2). It was meant only to add load.

**Not verified**: I did not run the full gate itself. Running every suite at once would take this slot's whole time budget. The load already on the machine was heavier than a gate run.
