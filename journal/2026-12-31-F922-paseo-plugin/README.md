# F922: Paseo plugin trial

- Studied Paseo 0.23.2 here: CLI, plugin SDK types (`paseo plugin init` scaffold in /tmp, not registered).
- Built `agent_runner/paseo_bridge.py` (+ tests/test_paseo_bridge.py): run page `/snapshot` -> decision cards, answers via `/act`.
- Built `paseo-plugin/`: Needs you screen + sidebar row, server RPCs, notifications for new items. `tsc --noEmit` passes.
- Report: docs/research/R-paseo-plugin.md (replaces / stays / retirement path).

Tried and failed:
- Installing into the person's Paseo: "Plugins are globally disabled" (pluginsEnabled off). Not flipped: their setting.
  Removed the entry again. Used a separate daemon (`--home /tmp/f922-paseo`, port 6799) instead: plugin status running.
- First load failed: `import.meta.url` undefined in Paseo's bundle; now the bridge finds python next to `agent-runner` on PATH, or AGENT_RUNNER_REPO.
- Headless web app (app-dist served locally, playwright-core + /usr/bin/chromium): connected, allowed the plugin, but no "Needs you" row showed.

## Not verified
- The plugin screen's look in Paseo's app (row did not appear in the headless web app; cause not found).
- Phone notifications (trial daemon had no relay).
- A real Needs you item answered from Paseo (answer tested against a fake run page only, to not answer the person's items).
- Retry session: brought the wip files over (the wip branch was behind main), review fix: seen list keeps items of projects whose run page is down.
- Not verified: tsc after that fix (node_modules not in this worktree). tests/test_windows_posix_scan.py fails on main already (reaper.py), not this task's files.
- Open from review: concept answers by option name untested against a real run page; sidebar row not showing in the headless app.
