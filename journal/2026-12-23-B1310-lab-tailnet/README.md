# B1310 Tools page Lab opens agent-lab's tailnet address

What I did:
- `web_lab.py`: dropped the `/lab` page proxy, `/lab/here`, `/lab/x/` relay, `rewrite()`, `target()`, `_page()`,
  `cookie_ok`/`lab_key`. Added `open_cmd()`/`open_url()`: run `agent-lab open --adapter <adapter or project root>
  --chat --tailnet --json`, take its `url`; exit 3 (Tailscale not up) falls back to `local` with a note.
  New route `/lab/open` (wired in web.py): 302 to the url, `?json=1` for JSON, a small note page on exit 3 / failure.
  `adapter()` also looks at `tools/lab/adapter.py`.
- Tools page Lab row (150-shared.js): Open now links `<Home>/p/<agent-lab key>/lab/open?t=…` in a new tab, not the
  agent-lab project's run page (B1337).
- Kept `start/refresh/stop_all/_forward` (device pages, watch tick and web_toolpage still use them).

Decision: `--adapter` gets the adapter file web_lab finds rather than the bare project root, because agent-lab's own
repo keeps its adapter in `adapters/agent_lab/`, which agent-lab F37's find_adapter does not search; with the root,
`agent-lab open` failed on agent-lab itself ("no adapter at .../adapter.py", tried by hand).

Reproduce (before): the new tests/test_web_lab.py run against main's code (git archive of main into /tmp):
`FAIL B1310: the /lab/x/ relay and its rewriting are gone`, `FAIL an adapter at tools/lab/adapter.py is found`,
`FAIL /lab/open is the lab's: False != True`, then a traceback (agent-lab never run). After: all pass.

Live check: `open_url(~/repos/agent-lab)` gave `https://omarchy-corsairai.beetal-ling.ts.net:10172/lab/chat?t=lab`;
`curl` on it answered 200. test_lab_proxy, test_lab, test_lab_cache pass.

**Not verified**: clicking Open in Runner Home in a browser (the JS only builds the href; test_lab_proxy checks it is
there); the lab started by the live check is left to stop by itself after agent-lab's 15-minute idle.
