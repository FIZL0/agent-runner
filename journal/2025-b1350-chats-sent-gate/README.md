# B1350: tests/test_web_chats_sent.py fails on main

Before (main 57b93bc8f): `python3 tests/test_web_chats_sent.py` -> 2 FAILED (node runs the sent responses / node runs the answer chats), `ReferenceError: chatFindField is not defined`.

Cause: F873 (29f287abe) made side() in 040-chats.js call chatFindField()/chatFindWant() from 092-chatfind.js; the test's node drivers eval only slices of the page plus stubs, so those names were missing. Not date-dependent.

Fix: stub chatFindField/chatFindWant (empty) in both drivers, beside the chatBar stub. After: all checks passed.

B1249 was about a different suite (test_off_limits.py); its check never ran this one, so it is unrelated, not missed.

**Not verified**: none.
