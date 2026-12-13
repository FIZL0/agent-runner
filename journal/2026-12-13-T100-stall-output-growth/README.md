# T100 stall check: tool output growth

Fresh on today's main (watch.py and test_watch.py unchanged on main since the wip base, so the same two-file change applies cleanly; no plan/CHANGELOG edits by hand).
Added watch.tree_out (wchar of the tool's process tree from /proc/<pid>/io); stalled() counts a tool whose output grows as working even with no CPU. Test test_stalled_output_growth: growing output past 70 min not stalled, silent one stalled. tests/test_watch.py passes.

**Not verified**: a real long I/O-bound tool in a live session (only the mocked-clock test and a real read of this process's /proc io).
