# F917 agy login form and agents-here status

- provider_login: antigravity is a login row; its terminal runs `agy login --no-browser` (no `run login`), and when it ends `agy login --status` decides done/failed; a sign-in tells `done` so waiting tasks reopen.
- agents_here: antigravity listed, state from `agy login --status` (via login.login_of), command `agy login`.
- tests: test_provider_login (new F917 section, lists updated); test_web_settings state dict takes antigravity's live state.
- Failed first: a local named `row` shadowed the test module's helper.

**Not verified**: a real Google sign-in through the run app's terminal (needs a person's Google account in a browser).
