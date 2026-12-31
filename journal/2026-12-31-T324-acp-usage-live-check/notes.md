# T324: live check of Copilot usage on the run page (F890b)

- Queried the live run page's /snapshot (port 38339): `usage` is `[]`.
- Its server (pid 725035) started 15:29:16; F890b landed on main at 15:31:52, so the live run still runs pre-F890b code. No `.runner/acp-usage.json` cache exists, which agrees.
- With current main code: `copilot_usage()` reads Copilot 84% (20553 of 129000 left); `rows(<dir>, wait=True)` gives `[{'name': 'Copilot', 'pct': 84}]`; `used_providers` matches runner.toml's `[models] provider = "copilot"`, so `usage_rows()` will include it.
- Did not restart the person's run to load the new code (not mine to stop).

**Not verified**: the live run page itself showing the Copilot row: needs the run to restart on the new code (next `agent-runner upgrade`/restart).
