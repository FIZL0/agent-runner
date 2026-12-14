# F706: chats wait on the person, and wait longer

- control_verdict: a chat whose last Claude turn ends in a DECIDE line, an open question (open_question) or a
  trailing '?' is kept ('it waits on the person: …') until the person replies; it is never closed nor filed
  under Needs you for idleness (the 'ask' verdict is no longer returned; its handling in close_controls stays, unused).
- control_idle default 3h -> 8h (config, control_cfg, docs, guide); QUICK_IDLE 5 min -> 30 min; TALKED_IDLE 12h -> 24h.
- 8h added to the Settings choices for control_idle.
- tests/test_runner.py: verdict tests reworked; DECIDE and question chats stay kept at 2h/30h/100h under every tier.

Tried: a blanket replace of times in the tiers test turned 24*H into 29*H; fixed by hand.

**Not verified**: none (test_runner and test_control pass; full gate run by done).
