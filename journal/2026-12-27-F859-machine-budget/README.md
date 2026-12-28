# F859 machine build budget

- New `agent_runner/machine_budget.py`: runs note their live slots+gates in ~/.cache/agent-runner/machine-budget;
  `hold` reads /proc/pressure/{io,memory} some avg60 against `[run] pressure_limit` (default 40, 0 off) and never
  holds when nothing is live on the machine; `jobs_env` gives CARGO_BUILD_JOBS / MAKEFLAGS -j = cores // live work,
  unless env or a cargo config (project or ~/.cargo) sets jobs.
- Hooked: `loop.fill` (notes + holds, logs once per spell), `slots.slot_env` (jobs env), `done.gate` (waits up to
  10 min under pressure, then runs anyway; jobs env).
- tests/test_machine_budget.py covers the brief's Check with fake pressure files.

**Not verified**: a real 12-run machine under load; the "machine busy" line shows only in the run log (run page log/status),
no dedicated badge on the run page was added.
