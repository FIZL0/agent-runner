# F890e Antigravity over ACP

Did: agent_runner/acp_agy.py (agy acp argv with antigravity.model_id, Google-login refusal via `agy login --status`,
environment without API-key/Vertex variables, Google-only auth-method filter). Hooked into acp.py the way F890d
hooked codex: PROVIDERS['antigravity'], agent_argv, main's refusal + env. With [run] acp on, slots.backend_for
now routes antigravity:<model> through the ACP client; off, antigravity.py's `agy -p` path is unchanged.
tests/test_acp_agy.py drives a fake agy (login status + fake ACP agent).

Decision: acp.py had to change (outside the task's files) for routing; kept to small F890e-marked hooks.
Mistake: one edit to acp.py was made with a python heredoc instead of the edit tool; the diff was checked.

**Not verified**
- A D task on antigravity end to end: agy is not installed on this machine (`which agy` finds nothing), so no login.
- That real `agy acp` takes `--model` and offers loadSession: unknown without agy; assumed like other ACP agents.
