# B1221 chat box autocorrect

- On main the composer `<textarea rows="1" data-in…>` in 070-plan.js has no autocorrect/autocapitalize/spellcheck/autocomplete attributes (grep for `autocorrect="on"` in main's file: 0), so tests/test_web_box_typing.py fails on main.
- Obvious: missing attributes on one line. Added them; the new test passes.
- grep of agent_runner/page: the only autocorrect="off" are on other fields (trusted networks, settings, terminal, keys); nothing global touches the composer.

**Not verified**: real iOS/Android keyboard suggestions — no phone usable for this repo here (iphone15 is driven only by iFizBox's tooling).
