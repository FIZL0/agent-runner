# T51 run the skipped check: frame swap into history measured

- B1039 already added the measurement (tests/test_web_chat_still.py test_swap): a same-origin frame stands in for ttyd.
- Ran it headless at 600 and 1280: frame top 381 at first paint, ready, armed and back; the history line sits on the frame line to the pixel. All checks pass.

**Not verified**
- A real ttyd frame (not the stand-in) was not used: the headless harness has no ttyd session; the stand-in covers the layout.
