# B1096 stall check kills a long, working tool

Reproduced: new test_watch `test_stalled_busy_tool` (mocked clock, fake child burning CPU for 70 min) failed on
the base: "no transcript activity for 66 min with a tool still running" (the hard 65-min cut in watch.stalled).

Fix: watch.tree_cpu() sums CPU of the session's process tree (/proc); stalled() counts a running tool as
working while that CPU grows (>0.5 s between looks), so quiet counts from the last look that saw work. The
65-min hard cut is gone; a tool with no CPU growth for [run] stall is stalled. Where CPU cannot be read
(Windows, no /proc) a running tool counts as working. `[run] stall` is a real setting again (default 1200;
removed from FIXED/REMOVED; words in setting_words.py, line in REFERENCE.md). stall_act.py needed no change.

After: the test passes (busy not stalled, idle stalled); test_settings, test_web_settings pass.
test_config's "status prints the line" fails on the base too (not this task).

**Not verified**: "output grows" is not watched separately — a tool's output is not visible to the run; a
tool printing with no CPU is rare. tree_cpu on a real process tree is not tested beyond Linux /proc parsing
in use; Windows falls back to "busy = working".
