# F849: tab bar's Chats opens the whole-page chats list

- There is no separate "chats view": on a phone the sidebar's Chats list lives in the ☰ drawer. The tab bar's
  Chats (now `data-chatstab`, no longer `data-chats`, so the popup switcher no longer opens) opens that drawer
  as the whole page (`.side.wholechats`: full width, ending above the tab bar; the scrim stops there too), so rows
  and actions are the very same. The tab is current while it is open; a second tap or Back closes it (a history
  entry is pushed). The ☰ menu keeps the usual narrow drawer.
- Handled by a capture click listener in 152-tabbar.js, so 183-click.js is untouched.
- Test: tests/test_tabbar_chats.py drives headless Chromium at 390 wide: tap, geometry, Back, ☰.

**Not verified**: on a real phone (touch, iOS safe-area) — no device here; the Chromium check covers the layout.
