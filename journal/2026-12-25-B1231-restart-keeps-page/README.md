# B1231: run page stays up across a restart on changed code

Cause: `watch_upgrade.restart_run` on Linux went straight to `os.execv`. The run page's server lives in the run
process, so its socket closed on exec and nothing served the page until the new process had imported, adopted the
sessions and bound again (well over the page's 8 s banner delay). Only the Windows path (F638's `hand_over_run`)
handed the page to the page-only process first.

Why F638's check missed it: it tested only the Windows path (mocked Popen, `plat.WINDOWS=True`); the exec path
everyone on Linux takes was never checked for a handover.

Before (main's code): new `test_linux_restart_keeps_page` in tests/test_watch.py failed:
`FAIL the page is handed over before the exec  got [('exec',)]  want [('page', True), ('exec',)]`.
Fix: `restart_run` calls `teardown.close_page(True)` before exec, so the page-only process serves the page until the
new run's `take_over` takes the port back. After: the same test passes; test_page_only passes.

**Not verified**: a live restart of a real run with a browser open watching for the banner (would restart the
person's live run here); the remaining short gap between the page-only process ending and the new run binding is
expected under the 8 s banner delay but not measured.
