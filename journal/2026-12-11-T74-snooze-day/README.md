# T74: snooze returning after a day

Snooze is pure wall-clock: set_snooze stores now+24h, snoozed_now drops it once past. Checked with simulated time: still snoozed at +86399 s, gone at +86401 s. Home reads time.time() on every snapshot, so after a real day it returns.

**Not verified**
- waiting a real 24 h on a live Runner Home: a session cannot wait a day; the clock-based logic was checked with simulated time instead.
