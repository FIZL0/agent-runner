# F686 Work tab (concept K44, option B)

- Sidebar: Work replaces Running now / Up next / Done rows (NAV_TOP = Needs you, Work, Goals, Concepts); the views stay for links and the run pill. Work's badge is the slot count `2/4` with ` · paused` / ` · stopped` (`slotBadge`, set in 040-chats.js's count map: one line outside the listed files, the sidebar's badges are drawn there).
- Work page: one section at a time by its pill: Running (badge in pill and head "Running now", PRs under it), Up next, Scheduled (if any), On hold (open), Done (last 3 + "Show all done" → the Done view). Goals left out (own row). Default section: Running while an agent works, else Up next.
- Number keys 1-7 (no modifier, not typing, no sheet): Needs you, Work, Goals, Talk, Devices, Settings, Concepts. Listener on window, not document: tests find 184-keys.js's `document.addEventListener('keydown'` by text, and an earlier one broke test_web_home's drivers (found and fixed).
- Phone tab bar: "Tasks" now "Work".
- Tests updated: test_web_work (order, badge/keys), test_web_shared (NAV), test_web_work_swipe (one section at a time).

Decisions: option B mockup shows 4 pills; Scheduled kept as a pill while anything is scheduled, so nothing becomes unreachable.

**Not verified**: the number keys by a real keyboard in a browser (only the pure `navKey` mapping is tested); screenshot checked at 390px from the swipe test harness only.
Next: a headless test pressing a digit key.
