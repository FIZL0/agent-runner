# F687 All projects page rework (option A of K45)

Did: All projects' Overview gets a bar (runs up · tasks running · usage, Pause all / Go on all, Stop all asking
"Let running tasks finish" or "Stop now", held 5 s with Undo); Needs you is one card per project (count, oldest age,
newest ask, Answer); projects sorted by most waiting; project cards compact (running titles on one line, landed as a count).
Home gained the actions `stop_now` (stop --force) and `stop_undo` (stop --undo).

Decisions: `needs` gives no ages, so an ask's age (and which is "newest") is from when this device first saw it
(localStorage `ar-ask-seen`). Usage is the open run's usage line (account-wide), absent on Runner Home's own page.
Undo works in the hold and, for a gentle stop on its way, after it (`stop_undo`); Stop now cannot be taken back.
Review fixed: Undo after send, Needs you cards by count across groups, the seen-times stored only on change.

Failed at first: test_web_device cuts this code and lacked `document`, `store`, `projectOrder`; guarded / stubbed.

**Not verified**
- No screenshot at 390/1280: Runner Home here serves the main checkout's page, not this branch; the markup is checked by node in tests/test_web_home_allprojects.py.
- Stop now / Pause all against real runs not pressed (would stop the other agents' runs on this machine).
- First gate run failed: names SEEN_KEY and needCard clashed with existing ones in the joined page (node checks of cut parts did not see it); renamed, then `node --check` on the whole joined script.
