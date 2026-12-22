# T193

v0.138.0 (with the T190 fix) is tagged, but the installed agent-runner that serves the run and Runner Home is still 0.136.0, so a sweep now would run the old, broken code. Upgrading the shared install mid-run would restart every running session, so I did not; blocked --until version:0.138.0, which reopens this once the run is upgraded.

**Not verified**: the sweep and Needs you count comparison; it needs Runner Home on 0.138.0.

## Reopened (version:0.138.0 passed)
The version check passed against the repo's own version, but `agent-runner --version` (the uv tool install that serves Runner Home) still says 0.136.0. A sweep would still run the old code. Upgrading the shared install restarts every session, so I leave that to the person.

**Not verified**: the sweep and Needs you counts; needs Runner Home on 0.138.0.
