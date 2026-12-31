# F903: red batch keeps riders that do not touch the failing suites

- `merge_fixable.split_red`: failing suites from `[run] failures` names or the gate's FAILED lines; each task's
  files (git diff base...task/X) mapped through the project's tools/test_since.py `pick`; tasks that hit a
  failing suite (or a core file) go to ALONE, the rest retry as a batch. No map / no names / all or none hit: old split.
- Hook in merge.batch_test just before the old "again alone" split (merge.py was not in --files; one small hunk).
- tests/test_merge_fixable.py covers it; test_merge.py still passes.

**Not verified**: a live red batch on the real merge queue (needs several tasks landing together failing a gate).
