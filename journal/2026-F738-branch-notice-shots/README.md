# F738 branch notice shots
- The notice had no drawing at all (only text + task helpers); added `lane_notice.html(notice)`: one line, newest 3 commits (+ "and N more"), buttons Bring in one / Pick commits / Bring in all (only "all" is the accent).
- Words: "not on this branch yet", task text "into branch X" (the `| lane:` marker stays, code reads it).
- Shots: preview page built from all page CSS + html(), `run shot` at 390 (light) and 1280 (dark): no overflow, wraps fine. The tall empty card in the shots is the preview's `.app` wrapper stretching, not the notice.
**Not verified**: the notice in the live run app's branch tab: no view calls html() yet (the tab is not built in this task's files).
