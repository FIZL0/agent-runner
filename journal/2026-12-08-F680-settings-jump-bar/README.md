# F680 Settings jump bar

- Made Work's jump bar shared (145-work.js): `JUMPS` registry keyed by the bar's `data-jumpfor`, `jumpBarHTML()`; click, scroll spy and swipe use it.
- Settings' default view draws its sections (page groups, Plan, Notifications, Sign-in (passkey + access), More) under the bar; each starts with an empty `data-jumphead` mark. More's pill opens Advanced.
- No bar while searching or in Changed (that branch draws no sections).
- Failed first: the node-sliced tests load 120-settings.js without 145-work.js, so the bar is optional when `jumpBarHTML` is missing; a source-string test wanted `typeof accessHTML==='function'?accessHTML()` kept.
- New test tests/test_web_settings_jump.py: headless Chromium at 390px, taps each pill, checks the head lands under the bar, scroll-to-top marks the first.

**Not verified**: swipe between Settings pills on a real phone (shares Work's swipe code, whose test passes; no touch test for Settings).
