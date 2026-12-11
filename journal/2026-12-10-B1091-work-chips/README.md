# B1091 Work tab chips jump to every section (phone)

Reproduced: new test `test_phone_chips_b1091` in tests/test_web_work.py (headless Chromium, 390px) failed on main:
on a phone only the picked section was drawn (`.workoff` hid the others), so Up next was not in the list next to
Running, Done and On hold, and tapping Up next swapped Running out.

Fix: 145-work.js no longer marks unpicked sections `.workoff`; a phone lists all sections (Up next with
"Nothing queued." when empty), and the existing jump code opens and scrolls to each head below the sticky bar.
Test passes with a full and an empty queue. Updated the old "one section at a time" phone check in
test_web_work_upnext.py and the rule in docs/style/parts.md.

**Not verified**: on a real phone (checked in headless Chromium at 390px only).
