# T236: rerun T208's skipped need-review check

- `.runner/need-review.jsonl`: last close/rewrite line at 1798256594 (Dec 25 22:43, B1234 rewrite).
- journalctl: "can't open file .../site-packages/run" still logged at Dec 25 22:43 ("could not reword B1234"),
  but that was before Runner Home's restart (Dec 26 00:57). Since the restart: no such error, and no new
  review lines: no new card has come up to review.
- So the check still cannot be read; blocked until a later date so a new card can show up.

**Not verified**: a sweep after the restart writing a close/rewrite line with no "can't open file" error; no new card came up yet.

## Rerun 2026-12-29

- need-review.jsonl gained a T245 rewrite line at 1798338381 (after the Dec 26 restart).
- journalctl since 2026-12-26: 0 "can't open file" lines.
- Check passes.

**Not verified**: none
