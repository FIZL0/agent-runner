# T85: reproduce tests/test_page_only.py failure under load

Ran 40 busy-loop python processes (32 cores) and 6 copies of `tests/test_page_only.py` at once,
with T75's fix (wait for page, web.url and the ask to go) in place. All 6 passed, including
"its page, web.url and the ask too". The failure no longer reproduces under load; T75's wait fixed it.
No code change.

**Not verified**: load from memory/disk pressure (only CPU load tried); a full gate beside other slots.
