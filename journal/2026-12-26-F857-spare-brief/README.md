# F857 spare_brief option
- Added [run] spare_brief = "proposal" (default) | "deep" (config.py DEFAULTS, SETTING_CHOICES so validation refuses others, setting words under Upkeep as a child of spare_limit, saved for this machine).
- spare_prompt.DEEP: the deep audit brief (one uncovered area, end-to-end audit, 3-8 plan add follow-ups, DECIDE only for a person's pick); prompt() picks by setting.
- Settings page JS needed no change: choices render generically from SETTING_CHOICES and words.
- Tests: test_spare (new test_spare_brief), test_settings, test_config, page/web settings suites pass.
- Failed first: hint/description too long for test_settings rules; shortened.

**Not verified**: a real (spare) deep session end to end (needs a run near weekly reset; the brief text is checked by test only). Settings page not screenshotted; the generic choice render is covered by test_page_settings.
