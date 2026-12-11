# F744: research outside findings queues itself

With `[run] approve` off, `merge.research_held` no longer blocks a research task whose diff changes code:
`research_queue` copies task/<ID> to wip/<ID>, files a normal-priority task (`plan_concepts.research_rest`,
its `files:` the code files) in the main plan and commits it, then rewrites task/<ID> with one commit that puts
each code file back as at the merge base, so the merge lands only the findings. One run-log line says so.
With approve on, or when the plan cannot be written (TODO.md busy), the Ship these changes? card stays.

Decisions: the code files return to their merge-base content (not main's), so the merge never undoes main's
newer work; the follow-up's kind is the build kind (F) and priority normal.

Test: `test_research_queues` in tests/test_merge.py (approve off and on).

First `done` failed the gate: test_runner's F36 research test expected the card with approve off (it now sets
`research_queue.asks` on), and merge.py went over the 1500-line limit, so the new code lives in
`agent_runner/research_queue.py`, and `block_research` moved there too as `research_queue.block` (only
merge.py used it).

**Not verified**: a task branch still checked out in a slot worktree when its ref is rewritten (the merge runs
after the session ends, so it should not be; not exercised). PR mode (`pr.py` also calls research_held) not tested.
