# F733: one Review entry per task

- Split F733: this part is per-task grouping; filed F733d (Review tab + Needs you count line + digest; overlaps F734),
  F733f (entry contents, Approve all, held-behind wording), F733e (answers carry keys; its `after: F733b` is a typo for F733f, noted).
- Brought the earlier attempt's work over from wip/F733 (its branch no longer merged cleanly with main, only plan/CHANGELOG).
- pitch._related: same task root (F9a/F9b/F9) or an after: chain (also to a part's task); shared files no longer group.
- open_due: a waiting change related to one in an open pitch joins that pitch.
- approve_wait default 30 -> 0; REFERENCE.md updated.
- tests/test_pitch.py: F2 now `after: F1` so the older tests keep their two-change pitch; new checks for parts,
  default opening at once, and a later part joining the open entry. Passes.

**Not verified**: setting_words.py hint still says "Groups related work together" (not in this part's files).
