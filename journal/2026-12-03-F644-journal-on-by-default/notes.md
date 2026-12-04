# F644 journals on by default

- `[plan] journal` default is now "journal"; `journal = ""` turns it off (Config.journal returns None).
- SETUP.md and REFERENCE.md updated; test_journal_default_f644 in tests/test_config.py.

**Not verified**: a real project's brief showing the newest entry end to end; the brief code already reads Config.journal, covered by test_plan_brief.
