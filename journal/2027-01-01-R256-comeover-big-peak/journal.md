# R256 comeover big-peak

Ran `agent-runner cost --days 1 --files` in comeover on omarchy-desktop (20 sessions, 423 turns).
File reads are 81% of tool-result tokens in context. Top: README.md (54 reads, 9%), the design doc (13 reads),
app.js, large Swift views, ACCESS.md (12 reads), check.sh. Exact-repeat commands are under 1%.
Cause: long iOS/web tasks (B39 etc.) read many large whole files early and keep them for every later turn.
No runaway, no runner bug. No fix task filed: nothing specific enough to change.

**Not verified**: the per-session view of B39 (189k); only the day's aggregate was read.
