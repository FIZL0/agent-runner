# B1090 idle-closed chat with a question stays up top

- Reproduced: new tests/test_chat_quiet_ask.py failed on main (closed_rows forced needs_reply False).
- Fix: closed_rows keeps chat_row's needs_reply (B983's tap-answered clearing lives in chat_state, so it still applies). Test passes.

**Not verified**: the page's Chats list by screenshot; the model field is what the page reads, covered by the test.
- Gate: test_config 'status prints the line' failed (already on main: claude_login_line read C.run with no settings loaded); guarded it in watch_usage.py.
- That first guard (return '' when C is None) broke test_no_claude/watch/web_home; real cause: watch_usage bound state.C at import (None). Now reads state.C when called.
- A third gate failed in done with no suite named; my own full gate loop then passed every suite: a load flake.
