# B1363: chat box loses iOS autocorrect

- Cause found: render() (150-shared.js) ran `setSelectionRange` (and the caret restore) on the focused chat box on
  every render, even when the box was the same element (kept by dockKeep since B1321). Live updates render often, so
  WebKit's word being typed/corrected was cut by a script selection edit each time: no suggestions, no autocorrect.
- Why earlier checks missed it: B1321/B1214 checked that text and caret stay exact, which a selection restore keeps
  true; none checked that the script does not touch the box at all.
- Before (main): tests/test_web_chat_input.py FAILED: "no script sets its value, selection or focus while it is typed
  in" got ['setSelectionRange' x7] want [].
- Fix: restore the caret/focus only when the box was replaced (nta!==ta). After: the test passes; test_web_chat_caret
  and test_web_chats_box still pass.

**Not verified**: on a real iPhone (no device here; headless Chromium only). run shot at 390 px not taken: the change
draws nothing differently.
