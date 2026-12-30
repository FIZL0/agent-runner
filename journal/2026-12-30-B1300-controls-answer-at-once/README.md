# B1300 Run controls answer at once, also on a loaded machine

## Why F859's check missed it
F859's check was about pressure files holding a start and the jobs setting; it never timed a run page control,
and F558's speed test mocks the subprocess runner as instant, so a slow `./run` start (5-15 s on a loaded machine)
never showed.

## Reproduced on main (before the fix)
New checks in tests/test_controls_speed.py, run on main's code with a subprocess runner that sleeps 5 s:
  FAIL pause answers in under 0.3 s (5.00 s)   (same for go_on, slot_add, slot_remove, slots_set, force, caps_on, stop, stop_undo)
  FAIL no new process was started
  FAIL at most two commands: [['slots', '-1'], ['slots', '-1'], ['slots', '-1']]

## Fix
- control_speed.in_process: when the run is up in this process (stop_now.ON_KEYS), pause/force [--off], slots N,
  stop and stop --undo are done here (send_key / ask_stop), printing the same text as the commands.
  start, stop --force, force ID, pause --all still run as commands.
- ui_model_controls.fast_call: page-only, a slots press made while one is on its way is merged and sent as one
  `slots N` after it (relative presses add up; an absolute count wins).
After: all checks pass (three -1 presses -> `slots -1`, `slots -2`; every FAST control < 0.3 s, no process).
In process, a pause press is sent as plain `p on` (no caller pids: the run's own ancestors are no agent).

Flaky under load: test_tray.py, test_web_home.py failed once while other slots ran, passed alone; untouched by this.

## Not verified
Not tried on the person's loaded machine (agent-lab); the timing is checked by the test with a 5 s fake.
