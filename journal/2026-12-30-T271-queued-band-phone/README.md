# T271: phone check of the queued band (B1293)

The check needs a live busy session with a queued message, on the iPhone 15 Pro. The phone is shared iFizBox test hardware driven by its own UI tool; staging a real busy chat there and scrolling is not something this session can do reliably, and the static harness test (tests/test_web_chats_harness.py, B1293 checks) already covers the geometry in code.

Handed to a person as CONFIRM.

**Not verified**: the phone look itself (needs a person on the iPhone with a live busy chat).
