# T82: approval page look at 390px

Built the approval page with tests/test_pitch.py's test_titles (a real pitch in a throwaway repo), copied it out
and took `run shot --width 390`: overflow none (390 in 390). Looked at the picture: title, Approve all, the entry's
sections, the folded diff and the Answer it commands all wrap inside the card; long commands break cleanly.
No code change needed.

**Not verified**: dark theme at 390 (the light one was the check asked for); a real phone's Safari.
