# B1287: idle chat processes stop sooner; the chat stays and resumes

Reproduced first: wrote tests/test_control_hibernate.py and ran it on main's code: 5 FAILED
(talked tier stayed 24 h under control_idle = 1h; a chat seen in a closed tab stayed pinned for the full 8 h;
a person-last / tool turn quiet for days was kept for ever). After the fix: all checks passed.

Changes:
- control_cfg: the talked and quick tiers are never longer than [run] control_idle (talked = min(24 h, control_idle)).
  With the 8h default, a talked chat now closes at 8 h (was 24 h); test_runner's tier test runs under 48h for its 24 h checks.
- control_focus.on_page: a chat seen in a tab stays pinned FOCUS_GRACE (30 min) after the tab left it, not control_idle.
- control_idle.stuck_why: a turn the person or a tool left unanswered for 6 h (and control_idle) stops its process.
- ui_model_chat._wake_closed: logs "control N: resumed in X s" from the message to the resumed session taking input.
Closing already keeps the chat listed and resumes it with --resume on the next message (B859), so "close" here is the hibernate.

Not done (left out on purpose): DECIDE / open-question chats are still kept live (F706); stopping them needs
the question card to survive the close; filed as a follow-up. An LRU cap of warm processes: follow-up too.

**Not verified**: the real resume time on the desktop (no live chat closed during this session); the new log line
"resumed in X s" shows it in the run log the next time a closed chat gets a message.
