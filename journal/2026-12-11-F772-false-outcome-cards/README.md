# F772 Stop false Needs you outcome cards
- tool_refusal (called by done) now refuses a --skipped-check whose words say it ran/passed, and a by-hand check an agent can do here (screenshot, browser, headless, local server) unless it names a device.
- filed_in(): ids named as "filed"/"moved to"/"split into"/"follow-up" in the done message, --did or --next count as --filed in on_done, so a partial goes to history.
- Tests in tests/test_outcome_actions.py; related outcome/done suites pass.
**Not verified**: none (the full gate runs in done).
