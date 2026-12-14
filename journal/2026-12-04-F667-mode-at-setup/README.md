# F667 Pick the mode at a repo's first setup

- `walk.py`: `modes()` reads WALK_MODES (084-walk.logic.js, the one list); `ask_mode()` asks once what the repo is for
  (Rapid/Careful/Production), writes [run] mode, then each recommended setting with its why: Enter accepts (left to
  the mode, no key written), n writes a hand value that wins. No terminal: careful.
- `setup.py`: `offer_mode` runs it on a freshly written runner.toml, before the F532 questions; the approve question
  is skipped once a mode is set (the mode offered it), else it would write approve=false by hand over Production.
- Page: Behaviour tab's mode change sets S.modeOffer; `modeOfferHTML` (065-walk.js) lists the recommended keys with
  why, marking keys set by hand as staying; OK closes it.
- Failed first: a `//` comment swallowed `settingsSave()` in saveMode (test_page_settings caught it);
  test_setup_models' mocked input was eaten by the new question (now patched like the other offers).

**Not verified**: the offer card's look on the page (no screenshot taken; drawn only after a click in Settings, the
headless shot tool cannot click).
