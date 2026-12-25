# B1223: an API refusal fails only its task, never pauses the run

- Before (main's code, copied to /tmp/b1223main with the new tests/test_no_commits.py):
  `FAIL the run is not paused after one` — a 400 image_dimensions_too_large paused the whole run (B858's setup_problem set PAUSED).
- Fix: `no_commits.setup_problem` no longer pauses or raises a STOPPED alarm; the refusal counts as one run with
  no commits for that task (`ended`), so two in a row block that task alone under Needs you with the API's words.
  An oversized image gets a plain hint (take smaller screenshots or leave them out); the next run is a fresh session,
  so the image is not re-sent.
- After: tests/test_no_commits.py and tests/test_no_commits_loop.py (B858 case updated to the new rule) pass.

**Not verified**: a live run with a real oversized screenshot (needs a real API refusal; the test feeds its text).
