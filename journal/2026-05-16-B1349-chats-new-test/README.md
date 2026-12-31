# B1349: tests/test_web_chats_new.py passes again

Before (main 3e4fd0c8c): `python3 tests/test_web_chats_new.py` -> `FAIL node runs the sidebar`, ReferenceError: chatFindField is not defined.
Cause: F873 (29f287abe) made side() in 040-chats.js call chatFindField/chatFindWant/chatFindRows from 092-chatfind.js; the test's SORT_DRIVER slices only side() and stubs its helpers, so the new ones were missing. Not date-dependent.
Fix: stub the three in the driver (Find a chat empty). After: all checks passed.
B1249's check missed it because F873 landed after it, adding the new calls.

**Not verified**: none.
