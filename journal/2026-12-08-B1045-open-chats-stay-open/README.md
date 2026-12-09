# B1045: chats open on the run page are not closed; an ended chat opened resumes

- Reproduced: main's `control_verdict`, with chat c7 open in a page, returns `('close', 'idle … min (talked)')`; it has no input for what is on screen. On this branch: `('keep', 'open on the run page')`.
- New `agent_runner/control_focus.py`: the page's `chat_focus` act (viewer, chat, visible) is kept in notes/chat_focus.json; `on_page(n, idle)` is true while a ping came within 90 s, or the chat was seen in a visible tab within `control_idle`. `control_verdict` checks it right after the rename rule.
- Page: 090-chats.js pings every 30 s, on a chat change and on visibility change; `feedLoad` sends `resume_chat` once per opening when /terminal says the chat ended and can resume (`chatAutoResume`, 091-chatfocus.logic.js). A failed resume leaves the Resume card.
- Tests: tests/test_control_focus.py.
- Tried and failed: first kept only one "seen" per viewer, so moving off a chat forgot its focus; now per chat.

**Not verified**: the auto-resume in a real browser against a real ended Claude session (needs a live chat to end); covered by the logic test and the existing resume_chat path.
