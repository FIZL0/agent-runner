# B1111 (with T93): a slot count set on a run that is up is kept for the next run

## B1111
- Reproduced: tests/test_settings_live.py's new `test_slots_kept` run against main's code (git archive main into
  /tmp/b1111main with the new test copied in) fails: "runner.local.toml holds slots = 3" (no file is written).
- Fix: `loop.keep_slots(n)` saves `[run] slots` with `config_settings.save_local_setting` after the `slots N` key and the
  `+`/`-` keys; `loop.ONCE` (set in `run()`) skips it for a `run once`. A refused save is logged, the run goes on.
- After: the suite passes: slots 3 writes slots = 3, `-` writes 2, a new run (config cache cleared, state.init again)
  starts with 2 while runner.toml says 5; a run once saves nothing.
- First try of the test failed on config's cache (`_cfg`), not the code: cleared it as test_next_run does.

## T93
- Not run: a live run with a lane task through a real agent session needs a second run loop and a paid agent session
  started from inside this slot, beside the person's own run of this project; blocked for a person to watch one.

**Not verified**
- A live run with a real agent session for either task (B1111's fix is checked at the take_keys level, not through the
  run page's +/- buttons or Home's; they all post the same keys).
