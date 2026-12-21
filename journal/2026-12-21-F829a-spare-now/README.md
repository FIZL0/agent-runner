# F829a spare now

- `[run] spare_limit` is now a choice: false / true / "now" (SETTING_CHOICES, words Off / Near the weekly reset / Now).
- spare.verdict skips the 24 h window when caps['spare_limit'] == 'now'; weekly_max, SESSION_CAP 70, one-open and proposals rules stay.
- `agent-runner spare now|on|off` writes runner.local.toml via save_local_setting (the run reads settings live).
- Tests: test_spare (new now-mode checks), config/settings suites pass.

**Not verified**: the Settings view's new choice control was not screenshotted (the setting changed from switch to a 3-way choice; settings page tests pass). A live run picking up `spare now` was not exercised end to end.
