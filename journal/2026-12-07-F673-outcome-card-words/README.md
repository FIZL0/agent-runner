# F673 outcome cards say plainly what the task did

- outcome.buttons(): 'Close, it is fine'; 'Queue: <idea>' only when the journal has a next idea; 'Drop the bug' on B tasks only.
- outcome.answer_of() maps old and new button names to the stored option keys (ANSWERS kept as keys, so outcomes kept before still queue).
- Card (need_detail): title is the task's title, summary is the agent's write-up line, lead is what is open; 'check skipped: X' now reads 'Not checked: X'.
- Touched ui_model_queue.py and need_detail.py too (outside the files line, one line each): they are where the card's options and lines come from.

**Not verified**: no screenshot of the live card; the page draws options/summary/lead it already drew, covered by tests.
