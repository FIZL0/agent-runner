# F850: API keys and tokens saved as Logins on the Tools page

Most of it already existed (F466a/b: the Login form, 0600 file or keyring outside git, write-only card).
Added:
- `run login use NAME --env VAR -- CMD`: gives the saved value in that one environment variable (e.g.
  CLOUDFLARE_API_TOKEN); stdin is empty then; output still redacted. Bad variable names refused.
- The card shows the last 4 characters (stored as `tail` in logins.json on save), only for values of 12+
  characters, so a short password is not half given away.
- Form wording: "Password, API key or token".
- Control brief: the Keys line (same length: the brief has 4 chars of room under BRIEF_MAX, a longer line failed
  test_control's "wording still carried inline") points at a new `guide keys` topic, which says where keys are
  and how agents read one. Task brief (brief.py) and the VERIFY line (ACCESS notes) name `login list` / `login use --env`.
- REFERENCE.md Logins section.
- Test: tests/test_device_page_forms.py test_api_token: save dummy token via the Tools op, card tail, no more of it
  on the page, 0600, not in any other state file, `--env` reads it back.

**Not verified**
- A screenshot of the card: only the text " (ends …xyz9)" was added to an existing line; not rendered.
- Logins saved before this change show no tail until their value is saved again.
