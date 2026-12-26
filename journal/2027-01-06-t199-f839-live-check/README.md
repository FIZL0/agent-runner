# T199 Live check of F839 (stale Needs you items)

## First pass (blocked)
- F839 was in no release yet; blocked with --until version:0.140.4.

## Second pass (reopened; installed 0.141.0 here and on omarchy-desktop)
- Live `agent-runner needs`: agent-runner still shows T188 beside T193; iFizBox still shows B669, B667, B698, B701, B708.
  iFizBox's skipped checks do fold into one "9 checks to try by hand" card (part 2 works).
- Ran `need_stale.actions` dry against the live plans (no plan edits) to see what a sweep would do:
  - agent-runner: T193 reads "Upgrade the installed agent-runner to 0.138.0", which the UPGRADE pattern missed,
    so T188 counted as newest and T193 would never clear. Fixed: `(update|upgrade) (the installed )?agent-runner to`.
  - iFizBox: only B669 matched. B701 ("how exactly were they added?") and B667 ("…or an older iFizBox build?")
    missed the ask pattern. Fixed. B708 is no "couldn't reproduce" question (kept, rightly).
    B698/B701 were asked 2026-12-21, under 7 days ago, so they stay until then.
- With the fix, dry run: agent-runner drops T188 and reopens T193; iFizBox drops B669 and B667.
- Test `test_live_wordings` in tests/test_need_stale.py holds the live wordings.

**Not verified**: a real Runner Home sweep shedding them live: no sweep line in either run.log yet, and the
fix reaches Runner Home only after the next release is installed. B698/B701 age out from 2026-12-28.
