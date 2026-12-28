# T212: run the check for B1224 on the live page

Did: opened the live run page (127.0.0.1, token from .runner/web.url) with headless chromium (`run shot`,
1280 wide, clicked Running now) while the real merge queue had 9 tasks, 4 of 16 gates running, one being repaired.
Also read `/snapshot` directly.

Seen:
- snapshot `stalled` is `{}` and `run.state` is Running while gates run: no Stalled.
- top pill says "2/5 working · 5 merging", not "Merge queue · finished".
- Merge queue rows say "Gate running N min"; only B1256 says "Being repaired"; the rest "Waits for a repair".

Check passes. No code change.

**Not verified**: the exact case with no slot busy at all: two slots (F856, this task) were working when
the shot was taken, and I cannot empty the live run's slots without disturbing other work. The
"no slot busy" path is covered by tests/test_ui_model_mqueue.py.
