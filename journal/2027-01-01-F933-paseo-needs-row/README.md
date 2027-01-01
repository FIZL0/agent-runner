# F933: why the Needs you row did not show in Paseo's web app

- Fresh trial daemon (`--home /tmp/f933-paseo`, port 6798, plugins on), plugin installed from this worktree,
  Paseo's web build served from /opt/Paseo/resources/app-dist on 8098, driven headless with `probe.js`
  (playwright-core + /usr/bin/chromium; logs console, page errors and plugin WebSocket frames).
- The daemon sends the plugin's client bundle in `plugin.catalog.get.response` (seen in the frames).
- Cause: on a fresh app the "Welcome to Paseo" setup sheet lies over "Allow plugin in this app?"; a normal
  click on Allow timed out (covered), so F922's run never allowed the plugin. Skip setup, then Allow:
  the "Needs you" row shows (desk: sidebar top, `desk.png`; 390 px: menu, under Plugins, `phone-menu.png`).
- Second problem: the screen showed "No module named agent_runner.paseo_bridge" (the uv-installed
  agent-runner is older). With AGENT_RUNNER_REPO set on the daemon the screen lists the real cards
  (`desk.png`, `phone.png`). The bridge now gives a plain message for that case; reloaded in the daemon
  (compiles, status running).
- Report updated: docs/research/R-paseo-plugin.md, Not verified.
- Trial daemon and http server stopped afterwards.

## Not verified
- Paseo's native phone app: needs the person's phone paired to a daemon with plugins on; the "phone"
  check here is the web build at 390 px.
- The new bridge message on screen (only compiled by the daemon; the old-install case was not re-run).
- Answering a card from Paseo: not pressed, to not answer the person's real items.
- Merged main: tests/test_settings.py failed on main (run.stack_max from F913 had no words); added them, then main got its own words for it; kept main's at the merge.
- Merged main again: tests/test_web_control_press.py used the removed 'status' view (F927); it now uses Work ('plan'), passes.
- Also fixed on main's behalf: test_web_talk (sidebar's 4th view is Work since F927) and test_windows_posix_scan (reaper.py's end_group killpg, guarded by an early return, counted in BASELINE).
- Main's test_windows_posix_scan failed on F934's guard hook text in gitops.py; added it to BASELINE. Earlier wip test edits were already on main, not brought over.
- Merged main: test_no_claude's 'main moves' commit ran with the slot's AGENT_RUNNER_SLOT and F934's guard hook refused it; the helper now drops that variable. Passes.
- Latest main fails test_web_toolpage (C122 removed web_lab._forward, still called); filed B1382 critical, blocked --after it.
