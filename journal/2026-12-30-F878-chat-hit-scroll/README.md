# F878 Chats search hit opens at the matched message

- A hit row carries `data-hitid` (the entry id chat_search gives); a capture click listener in 092-chatfind.js sets HX.goto.
- 092-history.js `pastSeek`: once the chat's history loaded, pages back (`?before=`) until the entry is in, arms the
  history over the session and scrolls so the message's first line stands near the top (`pastSeekAt` gives the line).
- Test: test_chat_search.py page test checks the hit id, HX.goto, and pastSeekAt; history suites pass.

**Not verified**: the scroll on a real running chat in a browser (needs a live session with a long transcript; the
headless test stubs history fetches so the seek's scroll position itself is not exercised).
- Merge with main: test_web_chats_new's sidebar driver lacked chatFind stubs (broken by F873 on main); added them. The click listener is guarded for stand-in documents.
