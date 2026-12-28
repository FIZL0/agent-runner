# T222 key_wake test robust

Race: every check gave the stop_now watcher thread a 1s wall-clock window; under gate load a watcher pass (git + STATE write) can exceed it. Now the test counts the watcher take-keys passes (Condition) and checks STATE after each pass; 60s limit only guards a hang. Ran 8 copies in parallel: all passed.

**Not verified**: the full merge gate under real load (runs at merge).
