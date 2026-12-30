# B1298c: the rest of a part-landed task keeps a whole title

- Added test_rest_whole_title (tests/test_part_landed.py): a long two-sentence title.
- Before the fix (main's part_landed.py): FAILED 3 checks: title cut with '…' at 70 chars, no "left to do" wording.
- Fix: rest_text uses new _first_sentence (whole first sentence, never cut); the session's last words read
  "(left to do, from its last session: …)". _title (the card's short title) unchanged.
- After: all checks pass.

**Not verified**: none.
