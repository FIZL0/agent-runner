# B1025 headless chromium tests: temp cleanup races chromium

- Reproduced the error with a stand-in (/tmp/b1025_repro.py: a thread keeps writing into <tmp>/chrome/Default while TemporaryDirectory cleans up): plain cleanup raised `OSError(39, 'Directory not empty')` 28/30 times; with `ignore_cleanup_errors=True`, 0/30.
- Fix: the chromium tests' temp dirs (test_lazy, test_web_concept_pick, test_goal_web, test_lazy_hints, and `_web.in_tmp` used by card_scroll/chat_caret/marquee) use `ignore_cleanup_errors=True`. Leftover files in /tmp are harmless.
- Did not chase waiting on chromium's children (crashpad etc.): they are not ours by pid, and pattern kills are forbidden.

**Not verified**: the gate with 3 slots busy was not staged by hand; the real chromium race is shown only by the stand-in. The gate under `done` runs beside the other slots.

Next: none.
