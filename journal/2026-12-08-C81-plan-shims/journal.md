# C81 remove the name-forwarding shims in plan.py
- Dropped the module `__getattr__` over MOVED and the `globals().update` from plan_split. plan.py reads plan_split through `_ps.X` (plan_split imports plan, so a name import would cycle).
- Rewrote every `plan.X`/`P.X` of a moved name in agent_runner and tests to `plan_<area>.X`, with an import; from-imports of moved names point at their module. plansync imports plan_merge inside its function (plan imports plansync).
- Merge/slots got their import into an existing line: a test keeps each runner module at 1500 lines.
- Full gate suites pass run one by one.

**Not verified**: none
