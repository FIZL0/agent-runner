# F906 Rapid mode: merges run no test gate

Did: new `[run] merge_test` (default true); `mode = "rapid"` sets it false unless set by hand. With it off the
merge queue's gate command is `true` (logged) and `merge.merge_gate` returns at once. The person chose this
("No tests on merge in rapid mode, like Paseo") to clear a merge queue of 24 tasks on 6 twenty-minute gates.

Tried: nothing failed.

**Not verified**: the nightly full run that should catch what untested merges break (from the person's chosen
option) is not built here; filed as a follow-up. A live run's merges with it on are checked only once it lands.
