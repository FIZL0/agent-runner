# B1064 Lazyrunner key bar: no J/K in the sidebar's bar

Reproduced: the new check in test_key_bar_one_line ("the list bar has no J/K") failed on the unchanged
189-lazybar.js. Fix: dropped ['J/K','reorder'] from LAZY_BAR.list; the ? sheet (LAZY_ROW_KEYS 'J K') and the handler
stay, checked by a second assertion. tests/test_lazy.py passes.

**Not verified**: none.
