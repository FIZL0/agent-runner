# B1189 The lab goes stale

**Reproduced (before the fix):** new checks in tests/test_lab_proxy.py run on main's web_lab failed:
`AttributeError: module 'agent_runner.web_lab' has no attribute 'rev_of'`. Main's start() returned the running lab whenever its process was alive, with nothing recorded about the code it started on, so a new agent-lab commit could never restart it.

**Fix:**
- web_lab: each running lab keeps the rev it started on (`rev_of`: agent-lab's checkout commit, or the own lab chat files' size/mtime). start() on another rev kills the old lab (waits for it), upgrades agent-lab and starts it again; `refresh()` does that for every running lab.
- device_page: a page command that runs the lab (`agent-lab` or `-m lab`) records `lab_rev`; `restart_stale_labs(pages)` upgrades and restarts the stale ones through their keeper.
- watch_upgrade: `lab_tick()` from the auto_upgrade tick, every 300 s in a thread (only with auto_upgrade on), calls both.
- Old processes no longer pile up: a restart kills the one it replaces.

**After:** test_lab_proxy all ok (same rev reuses, new rev restarts+upgrades, refresh restarts without opening). test_device_page, test_devices, test_watch_upgrade, test_watch pass.

Tried and failed: first version of the refresh check counted 2 because the earlier own lab was still in the table; the test now stops all labs first.

**Not verified**
- restart_stale_labs on a real device page running the lab (no test of the keeper path with a lab command; only covered by reading). The 11 old processes already running on this machine were not killed by me (not started by me).
