# B1047b Tailscale note actions

- Reproduced: tests/test_https_offer_actions.py on main's page part fails ("buttons in page part": the note drew `HTSO.d.how` prose, no action).
- Added agent_runner/https_offer_actions.py: state (missing / logged-out / unserved / served) and one action each:
  Install (tailscale.com/download + this OS's install command, copyable), Log in (`sudo tailscale up`), Turn on https
  (POST /https-offer/on runs `tailscale serve --bg <port>`; on failure shows the error and a sudo command to copy).
- GET /https-offer (run page and Runner Home) now returns offer_actions; POST /https-offer/on added to both (small edits to web.py, home.py, outside the listed files but needed to wire the button).
- The log-in state was not in the brief; added since "installed but logged out" otherwise had no honest action.
- After: test passes; headless shot of the three notes at 390px (after-390.png), no overflow.

**Not verified**: running `tailscale serve` for real on this machine (it would change this machine's Tailscale config); the shot is a static fixture with the page CSS, not the live page.
