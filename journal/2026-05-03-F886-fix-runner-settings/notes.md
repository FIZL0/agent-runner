# F886 Agents fix runner settings themselves

- Cause: the slot brief said "Never touch the main checkout", and runner.local.toml (git-ignored) lives only there, so agents blocked to ask the person.
- brief.py: that rule now excepts the main checkout's runner.local.toml; new FIX_SETTINGS paragraph (after the run-the-checks one) tells the agent to make a settings fix itself (runner.local.toml in place at its full path, runner.toml on its branch) and to block only for secrets, logins, physical checks or a person's choice.
- tests/test_brief_fix_settings.py checks the paragraph, the path and the exception. Brief and guide suites still pass.

**Not verified**: the end-to-end check (a real task whose fix is a runner.local.toml change lands with no Needs you item) needs a live agent session on such a task; only the brief text is tested here.
