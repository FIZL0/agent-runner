# B1191 Needs you: one card per device

- Before: tests/test_outcome_fold.py test_device_fold run against main's outcome_fold.py fails
  (TypeError: fold_same_cause() takes 1 positional argument; on main tool-/until- items never fold).
- After: outcome_fold.device_of + device-group pass after the F793 fold; ui_model_need.needs_rows passes
  {name: label} from shared_tools.specs(). Test passes; tests/test_web_needs.py passes unchanged.
- Folded tool-/until- ids are never put in `folded` (answer goes to tasks only).

**Not verified**: the live lumen Needs you page by eye (its run state is not here); covered by the unit test.
