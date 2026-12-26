# F855 checks the runner can do itself never go to Needs you

- New `agent_runner/prompts.py`: the self-check hint (simulator, Chromium 390 px touch, Wine, run logs/scratch run) and `confirm_refusal`.
- `done --blocked "CONFIRM: …"` naming a phone, Windows or run behaviour is refused with that hint unless it says it tried the simulator/Chromium/Wine/scratch run, or the check needs a login or real hardware.
- `tool_rematch.match` no longer picks a phone tool: no more `needs: iphone15` follow-ups/reopens. Updated the one test in test_tool_rematch that expected the old behaviour.
- Did not change the session brief text itself (brief.py is not on this task's files); the hint lives in prompts.py for it to reuse.

**Not verified**: a real end-to-end `done --blocked` in a live run (unit-tested the refusal function and its wiring only by reading main's order).
