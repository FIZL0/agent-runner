# F865a: launcher shows the localhost link first

- cmds.py: `local_of(row)`; plain and painted launcher draw localhost on top, "other devices: <link>" under it; keys c (other-devices) and l (localhost). `home_local(root)` gives Home-routed / page-only rows their localhost link (via web_urls.local_link), injectable as the `local` launcher action.
- No localhost link (or same as link): unchanged.
- tests/test_cmds.py: test_launcher_local_first_f865a, plain and painted.

**Not verified**: the real terminal look by eye (tests check the text and escapes); a live Home routing a stopped run.
