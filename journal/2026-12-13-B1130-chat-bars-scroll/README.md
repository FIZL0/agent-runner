# B1130: a chat's top bar and message box do not hide while scrolling (iPhone)

What I found (read the code on main, no change made):
- In a chat the phone tab bar is never drawn (`tabDraw()`: off when `S.thread`), so the bars in question are the top
  bar and the message box.
- They already hide on scroll by design (B192, `feedBars()` / `barAway()`, docs/style/scroll.md "The bar goes away",
  docs/style/session.md): scrolling **up** (toward older lines) 8px puts them away, scrolling **down** 8px or reaching
  the end brings them back. tests/test_web_live.py pins this ("away 8px up, back 8px down").
- The report asks the opposite: "scrolling down should hide them and scrolling up should bring them back". At a live
  chat's end there is nothing below, so with that rule the bars would only hide after reading back up and then down.

Tried: looking for a check that fails the way the person saw it. A test of the report's literal direction fails on
main, but only because the current direction is a deliberate rule; flipping it rewrites B192's design (the session's
lines filling the room the bars leave, `feedShare()`). Whether the person saw "never hides at all" (an iPhone-only
fault in `slimMay()`, e.g. a keyboard height `kbH` left set, which I cannot run here) or wants the direction flipped,
I can't tell from the report, so I blocked with a DECIDE rather than guess.

**Not verified**: the iPhone behaviour itself (no iPhone run page here; the iphone15 device is iFizBox's test phone
driven by its own UI script, not a browser on the run page).

## Session 2 (after the person's answer: "They never hide at all on my iPhone: fix that")

Kept the direction (up into older lines hides, down brings back); looked for a case where they never hide.

Reproduced in headless Chromium at 390x844, mobile emulation with touch, on the lab's run page (tools/lab.py) with a
long example chat (new fixture field `lab_long`). The lab's terminal draws no prompt the page reads, so the chat shows
its *whole* screen (`FD.whole`), as a real chat does while the agent writes text, runs a command, or with a CLI whose
prompt the page does not know. `slimMay()` refused the bars' going away for any whole screen (`!FD.whole&&!!FD.foot`).

Check failing on main's code (the slimMay line put back, the new test run):
```
  FAIL reading back up, the bars go away   got False want True
  FAIL the top bar is off the screen       {'thread': 'c2', 'slim': False, 'whole': True, 'top': 60}
  FAIL and the message box with it (the slim box stands for it)
```
Screenshot: before-scrolled-up-390.png (scrolled up, both bars still there).

Fix: `slimMay()` also lets a whole screen's bars go while its terminal stands off its end (`wholeBack()`: the normal
buffer's viewport above its base; a fullscreen/alternate buffer always counts). The frame keeps its size (no resize of
the session); the room the bars leave is the terminal's colour. Rule written in docs/style/scroll.md.

After: tests/test_web_chat_bars_scroll.py passes (all checks); after-scrolled-up-390.png (bars away, slim box),
after-scrolled-down-390.png (back). test_web_live, test_web_question_scroll, test_lab, test_web_chats_slimtap pass.

**Not verified**: on the person's iPhone itself (Safari, real touch, momentum): no iPhone browser here. Whether their
chat was a whole screen is my best reading; a chat whose prompt is read already hid its bars in Chromium before.
