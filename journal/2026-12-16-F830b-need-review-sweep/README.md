# F830b Needs-you review on every project

- New `agent_runner/need_review_sweep.py`: `sweep(root)` reviews every DECIDE/CONFIRM/BLOCKED item waiting in a
  project (old ones too, each once, keyed by task + words) with F830a's `review_item`; a close runs
  `run plan unblock` with the reason as note (the task reopens for an agent), a rewrite runs `run plan block` with
  the plain question, keeping the ask file and pictures. Each change goes to the project's run.log (shown on the run
  page's log) with its reason; `filtered(root)` lists them.
- `home.NeedSweep`: Runner Home sweeps every listed project every 10 minutes. Other machines: their own Home does
  the same once they run this version (no cross-machine call added).
- Concept approvals and STUCK waits are left alone (a person's approval, not a question to filter).
- Tests: tests/test_need_review_sweep.py (real `run plan` in temp repos, fake model); test_home and test_need_review pass.

**Not verified**
- Live check (Needs you list shrinking across real projects with the real model): needs Home restarted on this
  version; not done in an unattended slot to avoid restarting the person's Home and spending model calls on their real
  asks without their sight. Runner can check after landing.
- No dedicated run-page panel for filtered items: shown as run.log lines only. Filed as follow-up.
