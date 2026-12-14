# T95: look of the by-hand popup (the check F749 skipped)

- Shot the live run page (`.runner/web.url`), opened "Try these by hand": the device lines ("iPhone 15 Pro:",
  "Anywhere:") were still numbered steps. Cause: that server runs the installed agent-runner 0.123.0
  (uv tool), which is older than F749, not the repo's code. No fix needed in the code.
- Served this worktree's page over the real run's state on 127.0.0.1:43995 (`serve.py` here, look-only,
  only GETs made, killed by its pid after) and shot the popup at 390 light and 1280 dark: each device is a small
  heading ("iPhone 15 Pro", "Anywhere", "Phone") over a bullet list of its checks; no numbers, no heading among
  the steps, no sideways overflow. Matches F749's intent.
- No code change.

**Not verified**: on a real phone (the 390 headless shot stands in for it); the live page shows it only once the
installed agent-runner is updated past F749.
