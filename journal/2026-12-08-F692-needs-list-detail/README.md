# F692: Needs you as list and detail on a wide screen

- `needSplit()` (150-shared.js) marks `.app.needsplit`/`.needopen` on the Needs you view; CSS (150-shared.css,
  @container min-width 1100px) keeps the list to the left half and makes the need sheet a pane on the right half under
  the top bar, no scrim; nothing open, the right half says "Pick an item to open it here".
- Chose CSS on the existing sheet over drawing the detail inline: the sheet keeps its fields, videos and answers code.
- tests/test_web_needs.py: real Chromium at 390 and 1280. run shot at 1280 shows two columns; at 390 one column.

**Not done**: Talk with its chats as list and detail. The session frame's placement math (feedPlace, feedRoom) works on
the whole main column; moving it right of a chat list needs its own task (filed as a follow-up).

**Not verified**: none for Needs you (shot and test run here). The open item is not marked in the list.
