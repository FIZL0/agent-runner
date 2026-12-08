# F687 All projects page rework (option A of K45)

Did: All projects' Overview gets a bar (runs up · tasks running · usage, Pause all / Go on all, Stop all asking
"Let running tasks finish" or "Stop now", held 5 s with Undo); Needs you is one card per project (count, oldest age,
newest ask, Answer); projects sorted by most waiting; project cards compact (running titles on one line, landed as a count).
Home gained the actions `stop_now` (stop --force) and `stop_undo` (stop --undo; not used by the page yet).

Decisions: `needs` gives no ages, so an ask's age (and which is "newest") is from when this device first saw it
(localStorage `ar-ask-seen`). Usage is the open run's usage line (account-wide), absent on Runner Home's own page.
Undo is only during the hold; a sent stop is not taken back from the bar.

Failed at first: test_web_device cuts this code and lacked `document`, `store`, `projectOrder`; guarded / stubbed.

**Not verified**
- No screenshot at 390/1280: Runner Home here serves the main checkout's page, not this branch; the markup is checked by node in tests/test_web_home_allprojects.py.
- Stop now / Pause all against real runs not pressed (would stop the other agents' runs on this machine).
