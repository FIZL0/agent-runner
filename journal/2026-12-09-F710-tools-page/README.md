# F710 Tools page

- Renamed the run page's Devices page to Tools (NAV, title bar, REFERENCE, style docs; tab bar/menu read NAV).
- New `agent_runner/page_links.py` + GET /page-links (web.py) and `page/131-tools-links.js`: a Links section on Tools
  with the page's own addresses (Tailscale https, LAN, localhost) and Runner Home, each with Copy.
- Devices, sign-in invites, Tailscale note and the lab card were already on this page; kept in place.
- tests/test_tools_page.py: label checks, link labelling, and headless shots at 390/1280 via the lab server (no overflow; looked at them).
- Runner Home's own "Devices" tab (a different page, home side) left as is: out of this task's files.

**Not verified**: Runner Home row in Links (lab has no Home installed, so no snap.home); Copy on a real phone clipboard.

## Failed first try
- The first `done` failed the gate: five page harnesses locate the main click handler by the text
  `document.addEventListener('click',async e=>{`, and my new links part used the same opening, so they sliced the
  wrong code. Mistook it for a main breakage and filed B1050 (dropped once found); renamed my listener's opening.
