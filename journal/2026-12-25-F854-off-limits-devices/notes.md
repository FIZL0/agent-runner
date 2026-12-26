# F854 Off-limits devices

Did:
- `[devices] off_limits` setting (config DEFAULTS, setting_words); `agent_runner/off_limits.py` reads it from the
  project's settings and this device's file (`settings --device set devices.off_limits '["mba"]'` works as is).
- Enforced: the slot fence hook (`tools.fence_hook`, also the harness control path) and a new `fence-devices`
  PreToolUse hook in control settings refuse Bash calls running ssh/scp/rsync/sftp/mosh/`device ssh|copy`/`tailscale ssh`
  toward an off-limits name, its ~/.ssh/config aliases and HostName (Includes followed), the runner's devices of that
  name, and Tailscale peer names and IPs (`tailscale status --json`, kept 60 s). `run device ssh|copy` refuses too, and
  the brief's "Devices you may use" leaves such a device out.
- Told: every task brief and control brief gets a line naming them.
- Runner Home's Devices tab: an Off limits card, a switch per machine; a tap writes this machine's device file and
  each peer Home's (`POST /off-limits`, through `/dev/<id>/off-limits`). That is how "every machine" honours it.
- tests/test_off_limits.py (incl. a node run of the page part).

Decisions: per-machine device file + propagation through Home's peers, rather than a new synced store; a project's
runner.toml list also counts on every machine that has the repo.

**Not verified**
- A headless screenshot of the Home Devices tab: needs a running Home with peers; the page part is checked by node in the test.
- Propagation to a real peer Home (no second Home reachable from this session's tests).
- Person's own interactive Claude sessions (not run by the runner) get no hook.
