# T101: check B1112 live in agent-lab (redone fresh on main)

Did not reuse wip/T101-*; redid the check.

- Live evidence: agent-lab task C3 ("add the lab as a shared tool in runner.toml") ran in a slot on 2026-12-13, after B1112 landed (2026-12-12), and its journal `journal/2026-12-13-C3-lab-tool/journal.md` is in the external plan clone `/home/rycs/runs/agent-lab/plan`, committed as 7fbdfc8. So a live slot wrote its own journal there and the fence let it.
- The earlier attempt (wip/T101-4) also ran the real `run fence` hook from agent-lab slot s5: own journal allowed, another task's journal and plan/TODO.md denied.

No code change needed.

**Not verified**: none.
