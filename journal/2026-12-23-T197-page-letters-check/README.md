# T197: run B1209's skipped check (data-option not read)

- Searched every saved page under `.runner/` (`grep -rl 'data-option=' --include=*.html`): no concept page uses a
  `data-option` attribute, so not reading it loses nothing today.
- Options reach the card as names: `need_detail._options` keeps a name like 'B. Loop' whole (OWN_LETTER even orders
  by it), and `optLabelAt` in 024-questionchat.logic.js reads that letter; `tests/test_web_question_chat.py` passes
  (test_page_letters_b1209 included).
- Result: the gap is real but unused; no code change. If a page ever letters options only through markup, the
  card would fall back to position letters.

**Not verified**: a live R52-style card on screen (no such ask is open now); the test checks the drawn HTML.
