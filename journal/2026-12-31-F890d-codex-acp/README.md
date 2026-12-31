# F890d Codex over ACP

- New agent_runner/acp_codex.py: finds codex-acp (PATH, then ~/.cache/agent-runner/codex-acp, installing it there with npm on demand, else npx), passes the model as `-c model="..."`, reads ~/.codex/auth.json (CODEX_HOME) and refuses anything but a ChatGPT login.
- acp.py: 'codex' in PROVIDERS, agent_argv routes codex to acp_codex, main refuses before session start when the login is not ChatGPT. API-key auth methods (codex-api-key, openai-api-key) were already refused by acp.api_key_method, and *_API_KEY vars dropped by agent_env.
- provider_login.py: login-codex terminal runs `codex login --device-auth` while [run] acp is on.
- tests/test_acp_codex.py with a fake agent and fake npm; test_acp.py's on_acp check updated (codex now on ACP).
- Failed first: fake npm test with PATH=bindir only had no mkdir/chmod; added /usr/bin:/bin.

**Not verified**
- A D task on codex end to end with a real ChatGPT login: `codex login status` says "Not logged in" on this machine; needs the person to sign in.
- The real codex-acp package's model flag (`-c model=`) and auth method ids were taken from its docs/npm, not run here.
