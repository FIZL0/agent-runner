# F729a passkeys off-switch (server side)
- passkey.PASSKEYS_ON = False; web.py skips /passkey/signin, /passkey/register (GET, POST) and the 403 sign-in page; home.py skips passkey_route and passkey-cookie sign-in. Code kept.
- Tests: test_passkey and test_passkeys check the off state first, then turn it on for the existing passkey checks.
**Not verified**: the page's own Settings/Devices passkey UI still shows (agent_runner/page/*, not in this task's files); no browser check of /lab, covered by token tests.
