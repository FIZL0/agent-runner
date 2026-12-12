# T100 stall check: tool output growth

Added watch.tree_out (wchar of the tool process tree from /proc/<pid>/io); stalled() now counts a tool whose output grows as working even with no CPU (a remote build it waits on). Test test_stalled_output_growth: growing output past 70 min not stalled, silent one stalled. tests/test_watch.py passes.

**Not verified**: a real long I/O-bound tool in a live session (only the mocked clock test and a real read of this process).

Re-applied from wip/T100 (its plan/CHANGELOG edits dropped); test_stalled_busy_tool now mocks tree_out too so it never reads real /proc.

Retry (third attempt): applied only watch.py, test_watch.py and the journal from wip/T100-2 onto current main; test_watch and test_control pass.

Retry: took only watch.py, test_watch.py and this journal from wip/T100-3 onto fresh main (earlier merges conflicted in plan/CHANGELOG files). test_watch passes.
