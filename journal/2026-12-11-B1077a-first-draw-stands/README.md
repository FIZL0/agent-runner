# B1077a the first draw stands on the stand-in

- Harness: test_web_chat_still.test_first_open, 390px, touch emulated (matchMedia coarse), terminal sized from standCells, screen = transcript + tool lines + working line + prompt.
- Before (main code): stand-in last line top 366, drawn frame same line 218 (full) / 212 (short): a 148-154px slide. Tried first with a 44-col 17px frame: no slide seen (wrong measure: the last words row, not the stand-in line), and a 40-row screen that cut the prompt.
- Fix: feedDrawn reads the stand-in last line (standLast), feedLeadFrom finds that row in the screen and moves the frame down by FD.lead; a scroll down takes the lead first, a send or a chat change clears it.
- After: 366 = 366 in both cases, and stays.

**Not verified**: a real phone with a real ttyd/xterm (harness fakes the terminal); whether the person likes newer rows waiting under the box until a scroll.
