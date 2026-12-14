# B1117: leftover retries run in full; the brief takes wip/<ID>

Fresh on today's main (the wip branches were not reused, as the person said).

## Reproduced (before the fix, on main's code)
New test `test_with_no_commits` in tests/test_leftover_retry.py drives `leftover_retry.again` then
`no_commits.ended` (the loop's order) for 3 sessions. On main it failed:

    FAIL retry 1 brief starts from wip/R2
    FAIL after session 2 (retry 2 of 2 pending): no_commits does not block
         got {'R2': {'runs': 2, ...}}

## Fix
- `leftover_retry.retrying(tid)`: a retry is pending (record with runs, no ask).
- `no_commits.ended` forgets the task instead of counting a run while it is retrying, so only
  leftover_retry's DECIDE asks after the last retry.
- `brief_line` looks at leftover/<ID> and wip/<ID> (and -N), preferring the branch the record saved.

## After
tests/test_leftover_retry.py and tests/test_no_commits_loop.py: all checks passed.

## Not verified
- A live run with [run] retries = 2 (T106-style): needs a real slot session ending without commits; the test
  drives the same two calls in the loop's order instead.
