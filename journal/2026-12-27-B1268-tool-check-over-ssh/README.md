# B1268: shared tool check on a host over ssh

Before (main's runner.toml check, run here on omarchy-corsairai): `no iFizBox tools/ui-sim.sh in ~/repos on this machine`, rc=69 (missing); `run status` listed "iOS simulator: no iFizBox tools/ui-sim.sh ... 2620 min, 1 task waits".

Fix: `[run.tools.X] host = "..."` wraps the check as `ssh -o BatchMode=yes -o ConnectTimeout=8 HOST '<check>'` (shared_tools.on_host); runner.toml's simulator gets `host = "omarchy-desktop"`. REFERENCE documents the key.

After: the same check through on_host returned ('busy', 'lumen-T163') — present, held by another project's task. Test test_on_host (fake ssh on PATH): free, busy with quoting, ssh failure = unknown; passes.

Not verified: `run status` on the live run still says missing until this lands on main (the run reads main's runner.toml); the check itself was run for real over ssh above.

Tried first: `host = "omarchy-desktop"` in runner.toml; `run done` (main's code) refused it as an unknown key. So runner.toml's check calls ssh itself (verified: exit 75, 'lumen-T163'); the `host` key lands in code/config validation/REFERENCE for later.
