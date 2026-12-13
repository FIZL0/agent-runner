# T115: live check of the F783 research-task rule

- F783 merged 2026-12-13 14:53 (0c53a853c). Its rule is in `agent_runner/brief.py` (research brief) and the R kind's description in `plan.py`.
- Looked for a research (R) task that ran after that merge: none. The last R commits (R20, R30, R31) are from 2026-12-03..10; R33 is a merge-health question parked under Needs you, not a research session.
- So no live research task has followed (or broken) the rule yet. Nothing changed in code.

**Not verified**: a live R task ending quietly, or on a findings page with `done --ready`. Needs a research task to run after F783; none has. Re-check on the next R task that lands.
