# B1150 chat card hidden for a ticked concept whose build waits

- Why B1129's check (the K54 case) missed it: its fake plan had no K54 at all, so `all_gone` never saw K54 ticked.
- Before: new test `test_ticked_concept_build_waits_b1150` (K54 ticked in DONE.md, F763 build `[~]` in TODO.md,
  c254-like transcript with dead-tailscale.json and k54-close.json) FAILED on main: "both cards, K54 build still waits"
  (only the forwards card came back).
- Fix: `chat_settled.all_gone` counts a concept gone only when its build task(s) are ticked too.
- After: test_chat_question.py and test_chat_settled.py pass.

**Not verified**: c254's real transcript was not replayed; the test rebuilds its two option-tasks writes.
