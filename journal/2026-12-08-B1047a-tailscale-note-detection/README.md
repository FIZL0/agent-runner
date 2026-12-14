# B1047a Tailscale note detection

- Live check: this machine serves 8771->8770 and `offer(8770)` already gave false while `tailscale status` said Running.
- Reproduced a cause: with the same serve rule but Tailscale's BackendState not 'Running' (starting, slow, logged out),
  `web.tailscale_https_urls` returns [] and the page shows "Install Tailscale" on a machine that has it served.
  Before the fix the new test case (fake run, BackendState 'Starting') gave offer True.
- Fix: `https_offer.served_links` reads only `tailscale serve status --json` (via web_urls.serve_https_urls), so any
  serve rule proxying to the port counts, whatever its https port and connection state.
- Tests: serve 8771->8770 -> false; no serve -> true; serve for another port -> true.
- Slip: the first edit went through a python heredoc instead of the edit tool.

**Not verified**: the exact state the person saw (the live servers want a token; they may run older code), so the
reported case may have had another cause.
