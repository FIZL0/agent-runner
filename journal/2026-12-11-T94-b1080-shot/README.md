# T94: check B1080 at 390px

Built `build/t94/row.html` (not committed): the real page CSS (all `agent_runner/page/*.css`) and the exact chip row markup
090-chats.js writes for a busy session (Tasks 3, Working, Bypass, 2 shells, 3 agents, Update). `run shot --width 390 --dark`:
the Tasks chip stands first at the left edge, whole; "3 agents" and "Update" run past the edge inside the sideways-scrolling
`.schips` row, which is how the row is meant to work. B1080 holds. No code change.

**Not verified**: a real live agent session on a phone (the fixture uses the real CSS and markup but not a running session's
other dock parts); no live busy session was there to open.
