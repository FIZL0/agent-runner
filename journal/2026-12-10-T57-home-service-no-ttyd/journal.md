# T57: test_home_service without ttyd

- Ran tests/test_home_service.py: it failed ("and no run is up") with ttyd installed too, not because of ttyd.
- Cause: the page-only snapshot raised `AttributeError: 'NoneType' object has no attribute 'run'` in
  watch_usage.claude_login_line. C93 split watch_usage (and earlier watch_stop) out of watch.py with
  `from state import C`, but they were not in state.FAMILY, so `state.init` never shared C into them.
- Fix: added watch_usage and watch_stop to state.FAMILY.
- Checked: suite passes with ttyd, and with a PATH of /usr/bin symlinks minus ttyd (`which ttyd` found nothing).

**Not verified**: none.
