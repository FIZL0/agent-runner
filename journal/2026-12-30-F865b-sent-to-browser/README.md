# F865b: launcher says "sent to the browser"
- open_link now says "sent to the browser; if nothing opened, use: <url>" (stays as the launcher's status line).
- open_here swaps localhost for the other-devices link only on "no browser here" (ssh), so the localhost link stays on success.
- Test with webbrowser.open stubbed in tests/test_page_only.py.

**Not verified**: a real browser dying after launch (stubbed opener only, as the brief says).
