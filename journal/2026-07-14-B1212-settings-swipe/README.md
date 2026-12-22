# B1212: swipe right on Settings does not open the sidebar (phone)

Cause: the drawer swipe (agent_runner/page/186-swipe.js) ignored every touch that started on an input/textarea/select.
Settings is mostly text boxes and sliders, so many swipes there started on one and were dropped.

Fix: `fieldOwns(el)`: a field keeps its touches only while focused (being typed in) or when it is a slider (range);
an unfocused text box no longer blocks the swipe.

Check: new tests/test_web_settings_swipe.py, headless Chromium at 390x844 with mobile emulation and touch, real
settings from a fake repo; swipes from the left edge on each Settings section and one starting on a text box.
- Before (main's 186-swipe.js): FAIL "on the access section a swipe right from the left edge at y=300 opens the sidebar"
  (touch landed on INPUT.fld) and FAIL "a swipe right that starts on a text box not in use opens the sidebar".
- After: all checks passed. test_web_work_swipe.py and test_web_plan.py still pass.

Tried: the first version of the test passed on main because Settings never loaded (fetch stub hung); fed it the settings.
A slider still takes a drag from the left edge: by design (the test avoids slider rows).

**Not verified**: a real iPhone (Safari's own edge back swipe, touch target adjustment); emulated touch in Chromium only.
