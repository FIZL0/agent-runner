# F766 Status: batch merges as one group

- `merge_rows.batch_of()` reads the run log: the batch's leading task ("X: merging together with …") and what a task
  waits on ("X: finished; it lands after A, B, …"); each merging row now carries `batch` and `after`.
- `mergeGroups()` (030-shared.logic.js) groups rows; `mergeGroupHTML()` (076-status.js) draws a framed group with
  rows saying Merging (muted, not the accent) and waiters after it saying "Waits for the merge above".
- Tests: batch of 3 + one waiter + one lone row in `test_web_status_view.py`; `batch_of` unit check.
- Screenshot at 390px: status-390.png (static page built from the real page CSS and the same markup). No overflow.

**Not verified**: the live run page during a real batch merge (none was running); dark theme not shot (only tokens used).
