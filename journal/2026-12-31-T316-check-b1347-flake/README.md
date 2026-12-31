# T316: check B1347's flake is gone under load

Ran tests/test_merge_queue_run.py with B1347's change (main 3a1887344) 3 times in parallel, then 6 times in parallel next to another load: all 9 runs passed (exit 0). No code change.

**Not verified**: the full merge gate running beside other slots over days; 9 parallel runs stand in for it.
