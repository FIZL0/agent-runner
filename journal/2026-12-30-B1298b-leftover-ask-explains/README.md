# B1298b: the leftover question explains itself

- Found that B1298a was ticked on main but its code commit (abd9b397f) never reached main; this task is
  `after: B1298a` on the same files, so I cherry-picked it onto task/B1298b first (it brings its own test and journal).
- `_block` now writes an ask file (what the job is, how many tries, why each session ended from events.jsonl,
  how much is saved from `git diff --shortstat`, three options with plus/minus, Pick up recommended) and blocks with
  a plain line: `Finish the job "<title>" from the work its sessions saved but never committed? [Pick up from the
  saved work / Start over / Drop the job]` — no ids, no branch names.
- Answers: `tick` sees a task we asked about open again, reads the answer from its note: Drop → `plan_drop.drop`
  and commit; Start over → record `fresh`, brief says not to use the saved work; Pick up / anything else → brief
  starts from the saved work. Retries count again from 0.

## Before (code as of main + B1298a, new test copied in, /tmp/b1298b-old)
```
  FAIL R16: the question says what the job is
Finish R16 from its saved work on leftover/R16? Its sessions ended 3 times without committing [Start it again / Drop it]
  FAIL R16: no id or branch in the question
```
## After
`python3 tests/test_leftover_retry.py`: all checks passed.

**Not verified**: how the card looks in the run app (ask-file fields `details`/`options` are the documented
format; not screenshotted, the test checks the file). Answer matching reads free text; an unusual reply falls back to Pick up.
