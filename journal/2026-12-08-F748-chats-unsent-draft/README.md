# F748 Chats list: Draft label on chats with unsent text

- New `098-chatunsent.logic.js`: `chatUnsentNames(rows, texts)` (blank/whitespace is no draft) and `chatUnsentMark(html)` (adds `<span class="dsub unsent">Draft</span>` under the name).
- `040-chats.js` `side()`: reads `DRAFT_KEY(name)` for each top and Quiet chat row and marks those rows (chatRow in 060-chats.js left untouched, not on the file list).
- CSS in `098-chatdraft.css`, same second-line style as Draft rows.
- Test: tests/test_web_chats_unsent.py.
- Shots: `shot_unsent.py` here (lab server + DevTools, sets localStorage, redraws), 390 and 1280 dark: label shows, no overflow (unsent-390.png, unsent-1280.png).

Tried: `run shot` alone cannot set localStorage, hence the script.

**Not verified**: the label appears/disappears live while typing only on the next sidebar redraw (the list is not redrawn per keystroke); sending redraws, so it goes then. Not checked in a real browser session by hand.
