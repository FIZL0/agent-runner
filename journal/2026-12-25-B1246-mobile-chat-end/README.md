# B1246 Mobile chat cannot scroll to its end (not reproduced here)

Not reproduced on the current build (main at ef5adffd1, after B1236, B1232, B1228, B1219): no code change to the page.

## What I did
- Added `tests/test_web_chat_phone_end.py`: the lab's run page in headless Chromium at 390x844 with touch, a long
  (40 steps) still-working chat (c1). It checks that on open the last line above the agent CLI's prompt stands above
  the dock's first panel, then reads back up (two drags), grows the dock with a 120px Tasks panel while read back, and
  swipes toward newer lines in small and big steps; at every step where the terminal is at its end and the dock is
  back, the last line must stand above the box. Knobs: `LONG=n` (chat length), `BOX=0` (no prompt box: a whole
  screen), `SHOW=dir` (screenshots).
- `tools/lab.py`: a fixture's `lab_box` draws the agent CLI's own prompt box (full-width rules, `❯`) and mode line, so
  the page reads a prompt (not a whole screen) as with a real Claude Code session.
- Ran it on main with BOX=1 and BOX=0, LONG=40/7/4: every check passes; the last line sits 8-28px above the box at
  each step (see after-swipe-back-390.png).

## Tried that did not reproduce
- whole screen (no prompt read) and read prompt; short chat; dock growing while read back; slow small swipes back.

## Why the person's screenshot may differ
- The screenshot is from the other machine (paths /home/ryha, agent-runner 0.142.3 installed there, Claude Code
  2.1.358 in inline mode). Its chips and message box are see-through, which B1236 (in 0.142.3) made solid: so either
  the page there was loaded before B1236 and not reloaded, or the dock was mid-fade (coming back from the slim row)
  when it was taken. Why B1236's check missed it: its check only looked at panel opacity/backdrop over a session, never
  at where the last line stands relative to the dock; B1219's checked lines reach the slim box when read back, not the
  end. The new test checks the end, but passes here.

## Not verified
- The person's iPhone with a real, busy Claude Code session (inline mode) on the 0.143 build: needs their device; the
  lab's screen is a stand-in for Claude Code's, not the real one (a real session in the lab would spend tokens and
  is not deterministic).
