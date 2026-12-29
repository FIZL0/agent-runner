# T255: run B1244's skipped phone check

Ran it on this machine instead of a phone: `SHOW=/tmp/t255show python3 tests/test_web_chat_phone_end.py`
(the lab's run page, a long chat, headless Chromium at 390 px with touch). It measures the terminal's
last line against the top of the whole dock (`#dock .schips, .box, .tcard, .qcard`): all checks passed,
last line at 504 px, dock top at 532 px, also after swiping back to the end. Screenshot back.png showed
the last line above the Tasks panel and the box.

Tried first: `run shot` of the live run page with "Last chat" clicked; the chat did not load in time,
and done refused a CONFIRM for a person, rightly.

**Not verified**: a real phone, and a chat that has ended (the suite's chat is still working; the dock
measure is the same); no phone for the run page on this machine.
