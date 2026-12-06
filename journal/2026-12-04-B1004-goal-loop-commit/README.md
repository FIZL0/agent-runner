# B1004 goal loop commits its plan adds

- Repro: tests/test_goal_loop_commit.py on main's code: `M plan/TODO.md` left after goal_loop.tick queued R1 (FAIL).
- Fix: goal_loop.tick, after any 'queued', commits TODO/DONE through plan._commit (same rules as CLI plan add:
  main checkout only, not mid-merge/rebase, honours AGENT_RUNNER_NOCOMMIT, pushes like a hand edit). Test passes.
- Not done: plan_external (plan outside repo) goals go through _commit in whatever repo holds the plan, not plansync.publish.

**Not verified**: the live sunbird loop; checked only in the test repo.
Next: none.
