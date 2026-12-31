# F890c: control chats over ACP

- New `agent_runner/acp_control.py`: acp.py's client in chat mode (many turns, queued messages, Escape = session/cancel,
  image paths attached as image blocks, `<sid>.now` status, resume via session/load, page guide in the first turn).
- `control_harness.argv` hands off to it when `[run] acp` is on and `[models] control` has an ACP agent.
- Tried: reading the terminal through a text wrapper; a lone `\r` blocked (universal newlines/buffering). Now reads bytes from the fd.
- tests/test_acp_control.py: fake agent; passes. test_acp.py and test_control.py pass.
- Real Copilot (`copilot --acp`, default model): a chat turn answered "PONG". `gpt-5-mini` is not available on this login.

**Not verified**
- A control chat started from the run page on copilot publishing a page the run page shows: needs `[run] acp = true` and
  `[models] control = 'copilot:…'` on the live runner, which would move the person's own control chats; not changed here.
- The page is published by the agent running `run publish-page` in its shell (not a dedicated tool); relies on the model following the guide.
