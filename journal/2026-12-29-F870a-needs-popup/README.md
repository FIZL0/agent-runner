# F870a Needs you opens the Home popup

- Removed F702's opening in place: needInline, needExpanded, needExpandHTML, needSplit, needBodyHTML, the B1065 outside-click handler, the .needinline/.needexp CSS and needSheet's data-needfold. render() now calls talkSplit() directly (needSplit used to).
- test_web_need_close.py: opens F1 on Home and in Needs you, checks the sheet's markup is identical, no .needexp/.needinline, at 390, 1000, 1280px; Esc/Close/scrim close it.
- test_web_needs.py adapted to the sheet; test_web_need_top.py removed (it tested B1051's fold of the in-place card, now gone).
- These page tests called U.controls(), which crashes outside a run (state.C is None) on main too; they now pass `controls: []`.
- Removed 183-click.js's B1051 `[data-needfold]` branch too. Review caught a slip: conceptPickHTML's own `${fold}` (the More menu) was dropped by a broad replace; restored.

**Not verified**: test_web_sheet.py and test_web_home.py fail on main with the same U.controls() crash (not in the needs path, left alone); swipe down and #need-ID links not driven by a test here (same sheet code as Home).
