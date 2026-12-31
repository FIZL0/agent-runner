# F928 wire waste_logs into the waste watcher

- Watcher.look_disk now also runs waste_logs.clean (hourly, "end" mode only, like the other disk kinds), logs each removal to waste.jsonl, and keeps waste_logs.choices as `Watcher.choices`.
- `waste.clean_choices()` gives the Clean choices (big logs never removed by themselves, with size); `agent-runner waste` prints them.
- Test: fake run home with an ended session's big log (removed) and a slot's big log (a Clean choice); report mode removes nothing. First try failed: TMP/home was already used by the test, renamed to run-home.
- F911c's skipped check, disk on this machine (dry count, nothing removed): / 1.3T used of 1.9T, /tmp 18G; removable now: 0 ended logs, 1 temp folder (39 MB); Clean choices: none. So after would be about 39 MB less.

**Not verified**: a real removal on this machine (the dry count above only; removing would be done by Home's watcher). Showing the choices inside Runner Home's Clean page: that lives in vitals.py, outside this task's files.
