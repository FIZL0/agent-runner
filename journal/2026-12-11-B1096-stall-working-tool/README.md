# B1096 stall check spares a working tool

- watch.stalled(): while a tool runs, `tool_activity(pid)` takes a mark of its process tree (CPU ticks from
  /proc incl. reaped children, and the pid set). The mark changing resets the tool's idle clock; only quiet
  transcript and an unchanged mark for [run] stall is stalled. Off Linux (no /proc) the old 65-min rule stays.
- "Output grows" is read as: new processes or CPU; tool output is not visible to the runner (Claude Code holds it).
- [run] stall is a real setting again (default 1200), removed from FIXED and the removed-keys list.
- tests/test_watch.py: mocked clock, 70 min of CPU gain → not stalled; then idle → stalled after 20 min.

**Not verified**: a real 2 h suite under a live run (needs a long live session); Windows path keeps old rule.
