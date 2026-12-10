# F732 Lanes wiring — blocked

Read agent_runner/lanes.py and merge.merge. Landing a lane task onto lane/<name> means the merge's plan tick
(archive into DONE.md) would happen on the lane branch, whose plan main never sees, so the runner would pick the
task again. Which branch takes the tick is a design choice the concept leaves open; blocked on it, no code changed.

**Not verified**: none (nothing built).
