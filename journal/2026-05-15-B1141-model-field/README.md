# B1141: note glued into model: field

- Cause: `bug_evidence.linked` (plan add of a "still broken" bug) appended "(still broken after R25: ...)" after the
  keyed fields, so the FIELD regex read it as part of `model:`. (`plan note` appends " — TEXT", which the field
  parser already stops at.)
- Reproduced: new tests/test_model_check.py fails on main's code: "FAIL the link stays out of the model field,
  got "sonnet (still broken after R25: ...)" want 'sonnet'". After the fix: all checks passed.
- Fix 1: the link goes before the first keyed field.
- Fix 2: new agent_runner/model_check.py; slots.start blocks a task whose model: is not one token
  (haiku/sonnet/opus/model id/provider:model) with a DECIDE reason, instead of starting it.

**Not verified**: the full run loop against a live plan with a bad model (covered by unit test of stop_bad and
slots suite only).

- Re-attempt: carried wip/B1141 code over; re-ran on main bug_evidence: "FAIL the link stays out of the model field" (2 FAILED); with fix: all checks passed.
- Third attempt (task/B1141 on current main): brought wip/B1141-2 files over; tests/test_model_check.py on main code: "2 FAILED: the link stays out of the model field; a note stays out of the model field". After re-applying the fix: all checks passed; test_slots and test_bug_evidence pass.
