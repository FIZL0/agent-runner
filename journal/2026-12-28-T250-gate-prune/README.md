# T250 gate prune order

Changed slots.trim: incremental parts sort first and go to half the cap; other parts go only while over the cap. Test added in tests/test_disk.py (passes).

**Not verified**: the effect on the real openmx gate time (needs gates on that machine after landing; watch run.log for the gate 1 trim line and gate durations).
