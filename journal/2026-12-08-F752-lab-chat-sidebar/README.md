# F752 Lab chat as a sidebar

- Replaced the fixed 340px white aside in tools/lab_chat.py with a sidebar over the lab: a round Chat button opens it,
  ✕ closes it; open by default from 760px, closed below (remembered in localStorage; `#chat` in the URL opens it).
- Wears the run page's tokens (010-shared.css's :root blocks inlined at serve time), dark theme, the control chat's
  composer look (rounded box, accent mic, Send), serif agent replies.
- Dictation: a mic button using the browser's SpeechRecognition into the textarea. Not the run page's full talk code
  (171-talk-*.js): that is bound to the app's state (S, TK), so a small own version with the same look.
- Tap lines now read "Tapped: Phone layout of Needs you"; the selector/box detail stays in `detail` and the agent prompt.
- Checks: tests/test_lab_chat.py passes; run shot of /lab/chat at 390 (open via #chat, and closed) and 1280 looked at.
  The closed shot lists the offscreen aside "past the edge" but the page is 390px wide (no sideways scroll).

**Not verified**: dictation with a real mic (headless chromium has no mic; needs a person at a browser).
