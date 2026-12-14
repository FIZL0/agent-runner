# B1102: the lab's example chats are live

## Before (main's tools/lab.py)
- `GET /feed/c1?t=lab` gave an empty reply: the handler raised `AttributeError: 'NoneType' object has no attribute
  'notes'` (ui_model_chat.session_sid, no run state in the lab). `GET /terminal/c1` gave nothing either, so the chat
  screen had no terminal info and drew "This chat has ended".

## What I did
- tools/lab.py: `/feed/NAME` answers the example chat's lines from the fixture (`chat_talk`): c1 and the slots are
  working (a tool step last, "Working…" on screen), chats the fixture marks needs_reply (c2, c5, c9) end on a
  question, the rest are idle.
- `/terminal/NAME` and `/t/lab/NAME/…`: the lab starts its own ttyd per example chat, running
  `lab.py --chat NAME`, which draws those lines as the agent CLI does and then a prompt that only answers "The lab
  sends nothing". The ttyds end with the lab (srv.stop, and SIGTERM in main). The fixture needed no change.
- tests/test_lab.py: c2's feed is there and ends on its question, c1's ends on a tool step, /terminal/c2 is ok and its
  page is served (when ttyd is installed; it is here), and `--chat c2` draws the lines.

## After
- after-chat-c2-390.png, after-chat-c1-390.png: `run shot` at 390 of `/?t=lab#c2` and `#c1`: the chat shows its
  session (c1 with the Working chip and Stop), no "This chat has ended".

## Not verified
- Typing into an example chat's terminal by hand (needs a click and keys in a live browser); the `--chat` prompt's
  loop was run with empty input only.
