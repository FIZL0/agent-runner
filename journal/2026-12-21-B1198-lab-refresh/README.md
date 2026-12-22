# B1198 Built-in Lab never refreshed; device stop missed a running Lab tool

## Reproduced (before the fix, on main's code)
New suite `tests/test_lab_refresh.py` failed on main (see before.txt):
- `FAIL the page finds the stray child by its mark` / `FAIL B1198: device stop ends the stray child its start command left`:
  a start command whose process leaves its group (new session) goes on after the keeper writes "ended"; the page
  reads not running and `stop` leaves it: the "lab is not running" the person saw.
- `FAIL B1198: the tick upgrades agent-lab with no lab running here`: `lab_tick` only reinstalled agent-lab when a
  lab in this process or a stale device page was found, so with none the install stayed at its old commit.

## Causes and fix
- watch_upgrade.lab_tick: calls `web_lab.upgrade()` each look when agent-lab is installed, and logs
  "agent-lab changed: reinstalled it".
- device_page.lab_stale: a lab page whose record has no `lab_rev` (started before B1189 kept it, as the person's
  morning Lab tool was) now counts as old, and a page with strays counts as running; so it restarts.
- device_page.strays/stop: after the keeper wrote the end (this boot), processes holding that start's random mark
  in their environment are ended too; `devices.page_stop` says "stopped" for them.

After: all checks pass in test_lab_refresh, test_device_page, test_devices, test_watch_upgrade, test_web_lab.

## Not verified
- The real agent-lab Lab tool on this machine was not restarted by hand (it would stop the person's running lab);
  the exact way that morning's process escaped its record is inferred (no lab_rev / left its group), covered by tests.
