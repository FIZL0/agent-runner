# B1296b: a lab that does not start says why on a readable page

- Before (main): new test in tests/test_web_lab.py (fake agent-lab exits 2 with stderr) FAILED:
  `(502, 'text/html; charset=utf-8', True, False, False) != (..., True, True, True)`: the page had only the last
  stderr line, no link back to Tools, and no color-scheme/viewport scale (the black page on an iPhone).
  (The old raw-JSON /lab route is already gone since B1310; /lab/open is what the Tools page opens now.)
- Fix: open_url keeps the last 15 stderr lines and exit code; _note_page shows a heading, those lines in a
  wrapped <pre>, "Back to Tools" (/?t=<token>#tools), color-scheme light dark, initial-scale=1.
- After: test passes; `run shot` at 390px dark: readable, no sideways overflow.

**Not verified**: a real iPhone (shot at 390px dark instead); a real old agent-lab exiting 2 (fake used).
