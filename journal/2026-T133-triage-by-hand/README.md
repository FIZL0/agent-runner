# T133: triage the Try these by hand list

The list lives in runner state, `.runner/outcome/by-hand.json` of the main project (git-ignored, no command edits it),
so it was edited there directly; the old list is kept as `.runner/outcome/by-hand.before-T133.json`.

41 checks became 10:
- duplicates merged: chip taps (B1058 into B1091), chat staying still on open (B1077a, B1039 into T49), selection in
  history (T86 into T47), Antigravity (R31, F742, F750 into F775), phone looks (F721, T69, T82, B1120 into B1131);
- stale or tied to one old chat or card that no longer exists: T55 (opentennis K27), B1085, B1084, B1061, B1129,
  T132, T74 (wait a day), B1067 (no macOS/Windows here), F731d, T102, T113, B1137, B1124, F777, F779, B1093, F792;
- what the runner can run with a headless browser here (F759, F733d, B1095, B1105, B1060/T103) filed as T135 (low).

Check: the list sums to 10 checks (python json count).

**Not verified**: the run page's rendering of the shortened list (did not open the live run page; the list format
is unchanged, only fewer entries). The checks moved to T135 were filed, not run, here.
