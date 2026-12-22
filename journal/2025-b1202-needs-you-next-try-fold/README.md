# B1202 Needs you: Next try task and its outcome card are one item

- Added to `agent_runner/outcome_fold.py` a third `fold_same_cause` layer: a row whose title says
  `Next try at ... (<ID>)` (any nested id) takes the `outcome-<ID>` card into its `folded` list; its answer closes it too.
  Every Needs you title is then made plain (`plain_title`): nested Next try heads, `Run the check X skipped`
  wrappers, a leading task id, bracketed ids and commit hashes go.
- Reproduced: new `test_next_try_fold` in tests/test_outcome_fold.py, run against main's outcome_fold.py, FAILED:
  "shows once" got ['outcome-B695', 'B698'], "its answer closes the outcome card too" got {} (then AttributeError: no plain_title).
  With the fix: all pass. Suites touching needs_rows/fold (16 of them) pass.
- Tried first: next_try_of took the first (innermost) id, which missed outcome-B695; now every id in the title is tried.

**Not verified**: iFizBox's real B695/B698 cards (that project's notes are not on this machine); the shape was rebuilt in the test.
