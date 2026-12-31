# T297: screenshot of a chat question card with its paragraph (B1336's skipped check)

- `make_fixture.py` runs a reply through `chat_question.asks_of` (the real path: context + vague flag), then writes a page
  with all of the run app's CSS and the same markup `chatNeedCard` (050-home.js) draws.
- `run shot` at 390 (light and dark): `card-390.png`, `card-390-dark.png`. The paragraph sits under the question in
  small grey text, above the chat name; buttons and answer box fit; overflow: none.
- No code change needed.

**Not verified**: the card in a live run app with a real chat (no live chat question on this machine to point at);
the markup is copied from chatNeedCard by hand, so a later change there is not reflected here.
