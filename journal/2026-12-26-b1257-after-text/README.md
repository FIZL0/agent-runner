# B1257: after: with text behind the id held a merge for ever

## Before (main's code)
`python3 tests/test_after_text.py` on main failed:
- FAIL after: is the bare id  got ['B1a (still broken after T5: words', 'more words)']
- FAIL held before B1a lands  got ['B1a (still broken after T5: words', 'more words)']
- FAIL status names B1a  got 'Waiting for a gate'
- FAIL lands once B1a is on main  got None

## Fix
- `plan.fields`: the `after:` value drops text in brackets (closed or not) and each item keeps its leading id
  (`T2 later` -> `T2`); `all`, `all above` stay. Every reader of the field goes through `fields`.
- `merge_run.QueueRun.state`: a pending entry held by its after: tasks carries `waits`; `ui_model_mqueue` says
  "Waits for B1a" instead of "Waiting for a gate".
- Filing: `bug_evidence.linked` already puts "(still broken after X: …)" before the first keyed field (B1141);
  the sunbird line came from before that, so no change there.

## After
test_after_text passes; plan, plan_wait, plan_brief, merge_after, merge_queue(_run), ui_model_mqueue,
ui_merge_queue, bug_evidence, until_plan suites pass.

**Not verified**: the live sunbird queue (B111) itself; checked with the queue logic and fields only.
