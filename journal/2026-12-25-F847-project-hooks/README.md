# F847: project hooks ([hooks] idle and merge)

The task's text changed from an AltStore tool to generic hooks after this branch was cut; the branch was moved up to
main to get the new text. AltStore itself lives in comeover.

- `agent_runner/hooks.py`, called at the end of each tick (`loop_after`), one hook at a time on its own thread.
- **LANDING is held while a hook runs**, not MERGE: every move of the main checkout takes LANDING, while MERGE also
  covers gates and plan bookkeeping. So gates go on and only the landing waits. The cost: a long hook delays landings
  and a project-side Settings save (which says so).
- **"New merges" are landed events** past a byte offset of events.jsonl, not commits: plan commits move main all the time.
- **The first tick after a hook is set only notes where main is**, so setting one runs nothing for old work.
- **The note is written before the command starts**: "never twice for one commit" wins over retrying a failed or stopped one.
- The daily clean-up of the main checkout (`main_clean.BUSY`) and a hook never overlap: it could delete a build under way.
- A due restart goes before a hook; a stop, a restart and a power-off wait for a running one.
- After `s!` the thread keeps LANDING, so a waiting merge does not start to land while the process exits.

**Not verified**: a real push to a phone, and a hook in a real run (the suite drives the tick, with the push faked).
