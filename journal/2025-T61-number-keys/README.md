# T61 number keys in a real browser

Added tests/test_web_number_keys.py: headless Chromium, keys sent with DevTools Input.dispatchKeyEvent (the browser input path, not a synthetic KeyboardEvent). Keys 1-8 open each sidebar entry, number pad 1 works, Ctrl+2 and a 2 typed in a box do not switch. All pass.
First try waited on goView("work") in the driver, which never set the ready flag; dropped it.

**Not verified**: a physical keyboard on a person's desktop (CDP input is the closest here).

Gate failed in test_config (status crashed: watch_usage imported C from state before init; C93 split left it out of state.FAMILY). Added watch_usage to FAMILY; test_config passes.
test_watch then failed the same way: it patched watch.C, the code now reads watch_usage.C; patched both.
