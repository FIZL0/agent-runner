# B1186: tests/test_merge.py failed on main under parallel gates

- Run alone (and 3 or 8 copies in parallel) on main 262cf9ddeb: passed every time, so no failing output was kept by the runner (the red-main filing keeps none).
- **Before (fails on main):** 20 copies of `tests/test_merge.py` in parallel on main's code: 3 of 20 failed, all in `test_edits_held` (B1034):
  `FileNotFoundError: .../agent-runner/.runner/asks/B7.json-tmp -> .../asks/B7.json` and `No such file ... asks/B7.json`.
- Cause: `asks.ask_file`/`edits_held.held`/`forget` default to `S.cfg()`, the config of the folder the test runs in, so the test wrote B7.json into the **real** main checkout's `.runner/asks/`. Several gates at once (the merge queue runs 4-5) raced on that one file: one copy's `forget` removed the file another was reading or renaming. The F823a gate and its rerun on main alone both ran while 4 other gates started (01:26:35), hence "fails on main too".
- Fix (test only): pass the test project's config (`c=S.C`) to `ask_file`, `held`, `forget`; a new check says the ask file is inside the test project.
- **After:** 20 copies in parallel: 20 of 20 pass.
- Why B1183's check missed it: B1183 was a different suite (test_windows_posix_scan); its check ran that suite, never test_merge under parallel load.

**Not verified**: none.
