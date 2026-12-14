# F771 Tools page: Launch section

- `web_tools.launches()`: released (`agent-runner`), upgrade-then-start, the main checkout's `run`, and each task/* or wip/* worktree's `run` (from `git worktree list`, at most 8, paths shell-quoted).
- Served in GET /page-links as `launches` (page_links.py), drawn by `launchHTML()` in 131-tools-links.js above Links, reusing the links' Copy button (keys `l<i>`).
- Tests: tests/test_web_tools.py (commands, quoting, detached skipped, cap, page draws it); test_tools_page.py adjusted.
- Tried: `./run --version` from this worktree starts this build (0.122.0).

**Not verified**
- How the section looks: the Tools-page screenshot harness in test_tools_page.py already shows "Could not reach the run page to read the tools" (that was broken before this change), so neither shot shows the Tools content.
