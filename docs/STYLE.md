# Style rules

How the run app (`agent_runner/web_page.html` and its parts in `agent_runner/page/`, CSS and script files named by area, in the order they are joined by the server into one page (an area has several where its code sits among another's: moving it would change the cascade or the order scripts run); Runner Home's page too) looks, moves and speaks. Every change to it
follows these rules, and a change that needs a new rule writes it here in the same commit. The page's tests are one file per area,
`tests/test_web_<area>.py`, matching the parts (helpers shared by them are in `tests/_web.py`, which the gate does not
run as a suite); `test_style_f83` in `tests/test_web_shared.py` checks the ones a machine can check. The words for things are in [GLOSSARY.md](../GLOSSARY.md);
what the app does is in [REFERENCE.md](REFERENCE.md#the-run-app).

The terminal UI has its own colours (`theme.py`), but shares the words, the order of things, and the one list of run
controls (`ui_model.RUN_CONTROLS`).

## Ground rules


- **Calm.** The run is the subject. One accent, one action that stands out per card, no decoration that says nothing.
- **Phone first.** Draw it at 390px wide, then give it room. Nothing scrolls sideways but code. The layout switches on
  the app's own width (`@container (min-width:760px)`), never on the device's.
- **Both themes.** Every colour is a token with a light and a dark value. Look at both before you finish.
- **Say it once.** A fact, a control or a list lives in the snapshot (`ui_model.py`) and every view draws it from there.
- **Reuse.** Use a class or helper below before you write one. Two places that need the same thing share it.

## Read only your part

Read this page, then only the file for what you change; a new rule goes in that file.

- [Tokens](style/tokens.md)
- [Parts](style/parts.md)
- [States](style/states.md)
- [Instant feedback](style/instant-feedback.md)
- [Words](style/words.md)
- [Drawing](style/drawing.md)
- [Motion](style/motion.md)
- [Scroll](style/scroll.md)
- [The session](style/session.md)
- [Touch, keys and access](style/touch-keys-access.md)
- [Sound](style/sound.md)
- [Before you finish](style/before-you-finish.md)
