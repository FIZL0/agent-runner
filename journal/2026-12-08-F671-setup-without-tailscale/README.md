# F671 Setup without Tailscale

- `[run] web_https` now defaults to false: a run start no longer runs `tailscale serve` unless turned on.
- `home install` runs Tailscale Serve and the tailnet question only when the registry has `"https": true`;
  its phone line is now "Open it on your phone (same network):".
- New `https_offer.py` + GET /https-offer on run page and Home; page part `099-https-offer.js` shows
  "View it from anywhere with Tailscale" under Devices while no Tailscale https link exists.
- Decision: Home's switch is a registry key (`https`), since Home has no project config; the note names run.web_https.
- Tests: tests/test_https_offer.py; test_home_service install now checks no Tailscale words when off.

**Not verified**: the note's look in a browser (no screenshot taken); the gate covers the rest.
