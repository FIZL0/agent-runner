# T52: run B1043's lab check (Work layout)

Ran `python3 tools/lab.py --port 8791` (busy fixture) and shot the page itself at `/?t=lab` (not the /lab phone
frame) with `run shot --click '[data-view="plan"]' --wait .workmain` at 390, 820, 960, 1280, 1440px.

Result: passes. At 960/1280/1440 Work is one column, every card title is shown in full, status lines
("Working · 13 min", "Waits for F3 …") sit on one line. At 820 and 390 long titles end in an ellipsis on one line;
no word-per-line wrapping anywhere; no sideways overflow at any width.

First try with `#work` in the URL only showed Home: the view is picked by clicking the sidebar/tab bar entry.

**Not verified**: none.
