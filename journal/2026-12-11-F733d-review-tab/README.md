# F733d: Review tab for approvals

What I did
- `ui_model_need.py` (F733d section): the snapshot takes the PITCH rows off `needs` into `review` (each with the keys
  and short titles of its waiting changes) and adds `needs_review` {count, line "N changes to review"}; the digest
  card is drawn again from the remaining needs plus the review count. `review_approve(pid, keys)` runs
  `pitch approve PITCH KEY...` with the keys the tab showed (F733e), refusing anything not a pitch id and change keys.
- `digest.py`: `summary`/`card`/`push_due` take a `review` count ("… 3 changes to review."); the daily push reads it
  from the snapshot's `needs_review`, so changes alone still bring the push.
- Page: `155-review.js` (Review view, Needs you's count line, Approve / Approve all, an icon); NAV gets Review
  under Needs you with its change count as badge; Needs you counts the line once; the pitch card's Not this… / Ask…
  index now finds rows past the needs (`needAt`). The phone's tab bar keeps its five tabs (decision: no room; the
  count line and the ☰ menu reach Review). Number keys unchanged (tests pin navKey('9') to nothing).
- Tests: `test_review_tab_f733d` in tests/test_ui_model_need.py; tests/test_web_review.py (real page in headless
  Chromium: one count line in Needs you, no pitch card, each change listed, Approve keys, empty state).
- Looked at: Review at 390 and 1280, Needs you at 390 (run shot, no overflow).

Tried that failed: a first count line drawn as a bare `button.card` (fine visually, but changed to the `sums` card
helper like Home's rows); NAV_KEYS with Review on 9 broke test_web_work's navKey check, reverted.

Second session (12-11, again): the first attempt was parked as wip/F733d because the merge's gate hit a
Chromium timeout in tests/test_web_chat_open_still.py (not a file of this task). Brought the wip commit onto
today's main (only the T82 journal clashed; CHANGELOG/plan files left to `done`), ran test_ui_model_need,
test_web_review, test_web_chat_open_still, test_web_shared, test_web_work, test_web_chats_list, test_digest:
all pass. Review tab at 390 looked again (`run shot`, no overflow). The open-still timeout is filed as its own bug.

**Not verified**
- Whole gate: every suite passed but tests/test_runner.py, which fails the same 6 checks on the base merge
  db7e0c1f5 without my work (freeze._record IndexError); filed as B1108.
- Dark theme: `run shot --dark` on the file page showed the light theme (the page reads its own theme setting), so
  dark was not seen; colours are only existing tokens and classes.
- Approve pressed against a real run (the action is unit-tested with a stubbed call; `pitch approve` with keys is
  tested in test_pitch).
- The terminal UI and `status` still list pitches among Needs you (out of this task's files).
- The digest card on the page still shows only when an item has a recommended answer (B1049's rule, kept): with only
  changes to review, the card stays away and the count line says it; the daily push does count them.

## Third attempt (2026-12-14)

Earlier attempts parked on a merge conflict (CHANGELOG.md, now a union merge per B1148). Took wip/F733d-2's diff
onto current main; the one conflict was ui_model_need.py beside F793's same-cause folding, kept both sections
(folding runs in needs_rows, the Review split in snapshot, so they do not overlap). Suites ui_model_need, web_review,
web_shared, web_work, web_chats_list, web_needs, digest, outcome_triage pass.

**Not verified**: no new screenshots this time; the page code is unchanged from the attempt that took them.
