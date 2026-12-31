# F873: Chats search over every chat, ended ones too

What I did
- `agent_runner/chat_search.py`: finds chats by `controlN.sid` / `controlN.pid` (the .sid stays after a chat ends: 308 here),
  title from `controlN.name` (the person's) or `controlN.title` (minus "<repo> · N · "), text from the transcript
  through `feed_entries` keeping only 'you' and 'say' (no tool steps, output or thinking). Every word, any order, case
  ignored, across the title and messages; title hits first, then newest. A per-transcript cache keyed on size and mtime.
- `GET /chat-search?q=` in web.py, behind the page token like /plan-search.
- Page: `092-chatfind.js/.css`: "Find a chat" field at the top of the Chats list (not when the list is folded); with
  words in it, the hits replace the chat rows: title, how long ago, "closed", one line around the match. A tap is a
  `data-thread` row, so it opens the chat the usual way; an ended chat auto-resumes through the existing
  `chatAutoResume` → `resume_chat` path (works from `.sid`). Hooks: 040-chats.js side(), 183-click.js clear, 184-keys.js.
- Measured on this machine's real notes (308 chats): first search 0.53 s (cold read of ~400 MB transcripts), then 0.02 s.
  Test: 150 generated chats, the second answer 0.017 s.
- Screenshot at 390 px of the page part with stubbed hits: looks right, no sideways overflow.

What failed on the way
- A cheap line filter on `"content":"` missed json.dumps's `"content": "`; now it keeps lines with "user"/"assistant".
- Headless Chromium never ran the view transition's callback, so the tap test turns `startViewTransition` off.

Decisions
- "Opens the chat at that message": the chat view is the session's terminal; scrolling to an old message is not done
  here. Filed F878 (the hit carries the entry id for it).
- Matching words may be in different messages of a chat (the words are "in the chat"); the shown line is the newest
  message with the most of them.

**Not verified**
- Tapping a hit of an ended chat on a live run (it starts a real session): the resume path is the existing one, checked
  only by reading code (`resumable` reads `.sid`).
- Dark theme screenshot: only theme tokens are used.
