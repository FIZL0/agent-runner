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
