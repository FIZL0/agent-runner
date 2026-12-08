# B1024: words stay still when the chat's task card minimizes by itself

- `chatTaskAutoMin` (090-chats.js): on the F584a timer it measures the dock before and after the redraw; what the dock
  gave back is kept as `FD.give`: the stand-in's bottom (--feeddock) stays, and a drawn frame gets `FD.off` that much
  (pulled up, as by a scroll; a scroll down takes it back). Cleared on a hand minimize/show and when the chat closes.
- test_web_chat_open_still.py now watches 5.5 s and checks the card minimized and the last line never moved.
  Without the fix it fails (line moves 194 px); with it, passes.

Trade-off: a gap the card's height stays between the words and the box until a scroll down or a new open.

**Not verified**: the real session frame (ttyd) path (FD.off) is not run by the test, which uses the stand-in; checked only by reading feedSpot's hold logic.
