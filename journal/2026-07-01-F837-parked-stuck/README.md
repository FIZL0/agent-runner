# F837 parked stuck blocks

A block with no CONFIRM/DECIDE/BLOCKED label that waits on no task (STUCK) is now always shelved (parked) in plan.asks: off Needs you, status, since --needs-you and push; still in `plan waiting --all` and the shelved list. `done --blocked` prints a note telling the agent to phrase the one thing the person does, or use --after/--until. Tests: test_plan B35 test updated (bare stuck not listed, DECIDE still is); related suites pass.

Decision: reused the existing shelved list as "Parked" instead of a new list, to keep the change small.

**Not verified**: outside-event waits (upstream PR) are left to the existing --until checks; no new scheduled re-check added.
