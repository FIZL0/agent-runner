# B1277a: Needs-you review takes a second look on news

Reproduced: new tests in tests/test_need_review_sweep.py run against main's code (git archive main, test file copied in)
fail: "FAIL the landed task is in the second look", "FAIL the item is reopened", "FAIL F4 no longer waits on a person",
"FAIL the new note brings one second look", "FAIL the answered item is reopened". On main an item reviewed once is never
looked at again. After the fix all checks pass.

Fix (need_review_sweep.relook, run at the end of sweep): for DECIDE and BLOCKED items already reviewed, a second look when
the task's notes changed (at once) or tasks landed since the last look (DONE.md ids not seen then) and a day has passed.
The model gets the notes and the new landed tasks (newest 40); "reopen" with a reason -> `plan unblock` with the reason
noted (never ticked); "keep" or a broken answer changes nothing. State in .runner/need-relook.json. Items first reviewed
in the same sweep just record a baseline. Items reviewed before this change (no state yet) get one look if they have
notes or any landed task, so old cases like iFizBox's F594/T198/B717 are caught.

Decision: CONFIRM items are not looked at again (brief says BLOCKED or DECIDE).

**Not verified**: the real model (Haiku) on iFizBox's actual items; the tests use a fake model, as the brief's check asks.
