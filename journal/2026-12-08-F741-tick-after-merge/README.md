# F741 in-repo plans tick after merge (then sparse-checkout can drop plan/)

Looked at what moving in-repo plans onto the external plan's tick-after-merge path touches:

- `done.py` ~340-400: `later` only for `plan_external`; otherwise `plan.tick` edits the worktree's plan/ and commits it on task/<ID>.
- `land.record_landed` (~283-300) reads the branch's own plan line to say "merged, ticked / blocked / part"; with ticks
  held back as markers this state must come from the marker instead.
- `land.land_tick` only runs for `plan_external`; for in-repo it would have to tick plan/TODO.md in the merge
  (merge.py ~1334 archives ticked tasks into the merge commit) rather than publish a plan repo.
- Blocks (`plan.block` in `done --blocked`) also write the worktree's plan/; dropping plan/ needs them moved too
  (a block marker, applied at merge), plus notes, concepts (`plan_concepts.concept_done` files a task), `plan add`
  from a slot, `keep_plan` (B999a), `slot_prep.checkout` (B999c), `stranded.py`, `slots.py`, and the brief fallback.

This is a redesign of the core finish/merge path that every running task goes through; a mistake stalls or
mis-ticks all of them. Third attempt in this chain (F701, F740) found the same. Not done unattended: blocked
with a DECIDE on whether to schedule it as a planned piece of work.

**Not verified**: none (no code change).

## Outcome
The answer to the DECIDE was "No, drop the idea" (the runner took it after 3 days with no reply). Closed without a code change.
