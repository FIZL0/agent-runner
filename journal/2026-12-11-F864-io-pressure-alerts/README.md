# B1288 + F864 (vitals.py)

## B1288
- session_ended: ANY_SID in waits no longer blocks every folder; a folder quiet for STALE_AFTER (3 days) still counts as ended.
- tmpdir_leftovers(): folders right under CLAUDE_CODE_TMPDIR that are not claude-<uid> trees count toward the tmp footprint/alert (never auto-removed: we cannot tell whose they are).
- Updated test_auto_clean's ANY_SID check (30-day-old folder now goes, folders dated hours ago stay); new test_stale_with_unreadable_wait.
- On the nested "still broken after B1246/B1236/B1219" text in the brief: those are chat-page checks unrelated to vitals.py; nothing in them covered tmp clean-up, which is why they missed it.

**Not verified**: the real 130 GB claude-tmp on this machine was not cleaned by hand (auto-clean does it once landed).

## F864
- linux_io_pressure() reads /proc/pressure/io (some avg60, full avg300); linux_mem() now also gives swap_total/swap_free.
- alerts(): `<host>:io` when full avg300 > 25% or some avg60 > 60%; `<host>:swap` when swap > 85% used. The PSI averages are the "sustained" part; swap fill is sampled each walk and its alert id stays the same while it lasts, so it is pushed once.
- Test test_io_swap_alerts with a /proc fixture.

**Not verified**: a real I/O storm on this machine (would need creating one); covered by the fixture only.
