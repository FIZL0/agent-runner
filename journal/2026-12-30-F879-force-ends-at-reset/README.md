# F879 force ends at the weekly reset

- cap_hold: FORCE_SINCE (when force went on), `end_force_at_reset` (tick: notes since, ends force once the
  weekly window's next reset is more than a week after since; with no reading, after a week), `since_words`.
- loop_fill: the tick calls it before `capped` and logs when force ends.
- restart: watch_upgrade carries `forced_since`; `start_forced` restores it. STATE carries `forced_since`;
  the "caps ignored" status line says "on since …" and that it ends at the weekly reset.
- Tests in tests/test_background_caps.py; test_loop, test_status pass.

The "since" shows only in the caps-ignored line (when a cap is reached), not when force is on under the caps.

**Not verified**: a live run crossing a real weekly reset (would take days); covered by unit tests with timestamps.
