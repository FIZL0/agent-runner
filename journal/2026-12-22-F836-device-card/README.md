# F836 One Needs you card per missing device

Did: B1191 (outcome_fold) and F832 (need_device_fold) already folded by device, in two separate passes, so one
device could still show two cards with task titles. New `need_device_card.device_cards` runs last: merges every card
with the same device, pulls in plain BLOCKED/CONFIRM items naming that device (by-hand checks), and titles it
"Connect <device>: N tasks wait" (tool-/until- items not counted as tasks). `web_push.Pusher.notice` pushes once
per device: a new card whose device was already on the last look sends nothing (the lead may change as tasks join).
Test: tests/test_need_device_card.py (4 items on one tool -> 1 card, 1 push). Related suites pass.

**Not verified**: Runner Home's per-project push (notice_projects) is not device-deduplicated; it pushes on new
card ids only. The live run page look was not screenshotted (title text change only, no layout change).
