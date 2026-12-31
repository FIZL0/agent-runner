# F874 Search deeper under the Chats search

Done: Search deeper under Find a chat's hits (the accented main button when nothing matches). A tap sends the
`chat_search_deep` action (new module `agent_runner/chat_search_deep.py`): it writes a list of every chat (title,
date, first/last kept lines, transcript path) to `<notes>/chat-deep/<key>.chats.json` and starts one control
session (`new_control`, its first message starting with DEEP_HEAD) that writes up to 3 picks to
`<key>.answer.json`. `/chat-search` returns them as `deep`; the page polls while it runs and shows picks as rows
that open the chat. A double tap (page guard, plus server refuses a second while one runs for 30 min) starts one.
Search sessions are left out of hits and of later lists (`chat_search.is_deep`). It closes as a one-ask chat
(opened with its first message, so control's one-ask idle rule applies).

Decisions:
- "Cheapest model set for chats": control sessions start on `[models] control` with no per-session model hook in
  my files, so the prompt has the session do the reading in one haiku subagent. A per-session model would need
  control.py changes.
- Answer reaches the page through a file the session writes, not by parsing its words: chats show as a terminal,
  so buttons inside the reply could not be drawn.
- Code in a new module (its own area) instead of control_ask.py/090-chats.js; the page part is in 092-chatfind.js,
  where F873's search lives.

Real try (this project, 327 chats, list 147 KB): ran the search's first message with `claude -p --model haiku` on
the real list, words "the one where I asked whether using the runner is any better than just asking an assistant
directly". It picked c123 "Runner vs plain prompting" with a fitting why. Tokens: 24 input, 3585 output, 385k cache
read, 64k cache write; $0.015.

**Not verified**: a full run through the run app on the live project (starting a real control session there
from a worktree would add a chat to the person's list); the real try used `claude -p` with the same prompt instead.
Whether `control --new --no-wait` prints "control N" (else the search chat's name is found from its transcript).
