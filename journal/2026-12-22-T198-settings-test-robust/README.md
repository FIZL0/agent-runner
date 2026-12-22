# T198: tests/test_settings.py "failed under load"

It was not a race. The merge-gate log (.runner/merge-gate.log, F838's gate) shows two real FAIL lines:
- `C14: nor does any comment in DEFAULTS itself`: F838 adds `'decide_default_after': 48,  # F838: ...` to DEFAULTS.
- `a line for each setting, and none for another`: got `{'run.decide_default_after'}`: F838 adds the key with no line in setting_words.py.

Both come from F838's branch; on main the suite passes (1.2 s, no ports, no clock waits on the tested path).
So there is nothing to make robust in the test; the fix belongs on task/F838. I noted F838 with both causes.
No code change here.

**Not verified**: none (the cause is read straight from the gate log and F838's diff).
