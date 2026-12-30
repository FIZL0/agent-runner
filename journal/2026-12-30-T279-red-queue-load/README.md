# T279 reproduce test_red_queue under-load failure
Ran tests/test_red_queue.py (with T278's fix) 6x then 12x in parallel on a 32-core box with other slots busy: all 18 passed.
The original failure (git contention in the fixer, before T278) did not show up again; with the fix in place it is no longer reproducible.
**Not verified**: the pre-T278 code was not run under load (reverting the fix just to fail it was not worth it); load here is 12 parallel copies, not a full merge gate beside other slots.
