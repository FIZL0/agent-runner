# B1215: a content refusal (image over 8000 px) is resumed instead of started fresh

B1223 already made `no_commits.setup_problem` fail only the task (no pause). What was left: when the session
ended on the 400, `watch.cut_off` took it for a cut-off (the transcript's `error` kind is not `invalid_request`
for this refusal, e.g. `unknown` or missing), so the loop queued a resume of the same session, which sends the
same oversized image and is refused again, and again, up to RESUMES_MAX.

Why B1066's check missed it: B1066 tested that pause holds every child (gate pgid, release resume); it never
fed a session that ended on an API refusal, so the resume path for a refused request was never exercised.

Fix: `cut_off` returns None when the error text is a 4xx API refusal other than 429 (`no_commits.api_error`).
The session counts as ended, the task gets a fresh session next time, the run never pauses.

Check failing on main (tests/test_no_commits.py, test_refusal_not_resumed), see before.txt:
  FAIL an oversized image (error kind unknown) is no cut-off
  FAIL nor with no error kind
After the fix: all checks passed (test_no_commits.py, test_no_commits_loop.py).

**Not verified**: a real Claude Code transcript of this exact refusal (none on this machine); the test uses the
API's message with error kind `unknown` and with none.
