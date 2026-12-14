# F736 run page activity counts as in use

- in_use.touch() on every run page GET/POST (web.py); in_use() is true for RECENT=600 s after one.
- Control sessions are driven through the run page, so their requests count too; a live control session with no request does not.
- Test: touch -> in use, aged past RECENT -> not; runs before the SCHED_IDLE skip.

**Not verified**: a live run going back to normal priority when a phone opens the run page (slot runs at idle priority; unit-tested only).
- Fixed on the way: watch_usage.claude_login_line read C bound at import (None) since C93, failing test_config 'status prints the line'; it reads state.C now.
- test_watch patched watch.C but the function moved to watch_usage (C93): patch watch_usage.C too; claude_login_line falls back to state.C when its module C is None.
