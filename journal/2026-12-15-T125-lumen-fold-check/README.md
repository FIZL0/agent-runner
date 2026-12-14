# T125: F793's same-cause fold on lumen's real asks

- Read lumen's live Needs you lines over `ssh omarchy-desktop` (plan/TODO.md `[~]` tasks T37, T38, T39, T46, T48, T52).
- Only one billing ask is still open (T37); T10's old billing ask is answered and its wording is not in lumen's logs,
  so a second billing ask in other words was added to the real lines.
- Fed them through `fold_same_cause`: T10 folds into T37 (billing), T52 folds into T46 (it names T46, which it waits on),
  T38 and T39 (two different Windows VM checks) stay apart, T48 stays alone. Correct; no code change needed.
- Kept as `test_same_cause_lumen_live` in tests/test_web_needs.py.

**Not verified**: the fold on lumen's live run page with two open billing asks at once: lumen has only one open now
(T37); the real lines were run through the same function instead.
