# F655: build K40 option C, the daily Needs you digest

Built the approved option C of concept K40: no automatic answers; once a day a digest.

- `agent_runner/digest.py`: the line ("Needs you: 6 items, 2 older than a week. 3 items have a recommended answer."),
  the card state (closed for the day), the once-a-day push, Take all recommended (answers each DECIDE that has a
  recommended answer through the same `answer` action its button uses), Close.
- `[run] needs_digest` (default 9, the hour; "off" turns it off), with its Settings words.
- `ui_model_need.py`: snapshot `needs_digest`, actions `digest_take`, `digest_close`.
- `web_push.watch`: sends the digest push once a day to home screen apps with notifications on.
- Page: `page/099-digest.js` card first under Needs you; rule in docs/style/parts.md.
- `tests/test_digest.py`.

Decisions: only DECIDE items with a marked recommended answer are taken (concepts and pick sheets are not: approving
a concept starts a build). The concept mentioned "ntfy/mail if set": the run has no ntfy or mail, so the push is the
run's own web push. The push goes out from the run page's watch loop, so only while the run page server is up and a
device subscribed.

**Not verified**
- A real push arriving on a phone: needs a subscribed device.
- The card was not screenshotted with live data (no Needs you items with a recommended answer in a demo at hand);
  the logic is covered by tests/test_digest.py.
