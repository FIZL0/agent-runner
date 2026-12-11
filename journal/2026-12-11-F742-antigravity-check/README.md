# F742: Antigravity CLI host check

- `ssh ryha` does not resolve; ~/.ssh/config has `Host omarchy-desktop` with `User ryha`, which works.
- Ran there: `agy --version`, `agy --help`, `agy help login`, `agy models`, `agy usage`, `agy -p ... --output-format json` and `stream-json`. Filled docs/research/R31-antigravity-provider.md.
- Provider not built here: it is a CLI session kind, not a harness backend, and needs new modules beyond this task's files. Filed F750.

- Mistake: I ran `run done F742` with the shell in the main checkout, so its tick and CHANGELOG line were committed on main there (d904d5114) without the research file. The research and this journal are committed on task/F743 instead and land with its merge; main was not reset.

**Not verified**: `agy login --no-browser` flow (already signed in; logging out would break the host's login); behaviour at 0% quota.
