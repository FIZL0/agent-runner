# T235: make test_web_settings_swipe robust

The test waited fixed times (0.5-1.2 s) after a section jump's scroll glide and after closing the drawer. Under load the
glide or the drawer spring outlasts the sleep, so the next swipe or measure (slider avoidance, text box position) landed
mid-move. Replaced those sleeps with `settle(tab)`: polls until no scroll glide (MO.scroll), no finite running animation,
and #body's scrollTop and S.drawer unchanged over three polls (30 s limit).

Checked: passes alone, and four copies at once all passed.

**Not verified**: the exact failing run of T218's gate (its log was not kept here); the shared `swipe` helper in
test_web_work_swipe.py still sleeps 1.2 s after a touch, left as is (other suites use it).
