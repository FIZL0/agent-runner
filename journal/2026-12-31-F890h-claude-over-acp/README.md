# F890h Claude over ACP (partial)

Did: `agent_runner/acp_claude.py`: claude roles run on `@agentclientprotocol/claude-agent-acp` (PATH, else npx)
behind a new `[run] acp_claude = false` key (opt-in, so today's `claude` sessions are unchanged until it is on).
Plan login only: ANTHROPIC_API_KEY / AUTH_TOKEN / Bedrock / Vertex / BASE_URL dropped from the agent env,
API-key auth methods refused (acp.plan_methods), no ~/.claude/.credentials.json stops the session before start.
Model goes in as ANTHROPIC_MODEL. Wired into acp.on_acp / agent_argv / main.

Found live: claude-agent-acp starts in `auto` permission mode, so a `git push` ran with no
session/request_permission and the fence never saw it. Fix: `session/set_mode default` right after start /
load (acp_claude.ask_mode). Re-run live on claude:haiku with the Max login: `[git fence] denied`, push refused.

Tests: tests/test_acp_claude.py (fake agent: routing, env, login refusal, set_mode, fence deny, session id,
transcript). test_acp, test_acp_agy, test_acp_codex, test_acp_control still pass.

## Not verified
- A whole D task on opus landing end to end over ACP via the runner, and a control chat on opus publishing a
  page: not run (cost/time in this slot); next step.
- Plan usage limits/resets on the run page and cap holds for ACP claude sessions: the usage endpoint reader is
  login-based and should be unaffected, but not checked; claude-agent-acp has a quota-status module that may
  carry them over ACP.
- Subagents, skills, hooks, images, tells (promptQueueing): loaded by the Claude Code SDK from settings; not
  exercised.

Session 2: brought wip/F890h files onto current main (acp.py/config.py hunks re-applied); added Settings words for run.acp_claude and run.stack_max (the latter missing on main, failed test_settings). test_acp*, test_config*, test_settings* pass.

Session 3: the work is already on main (acp_claude.py, config key, acp.py wiring); test_acp_claude and test_acp pass. Nothing new to build here; the live opus D task, usage on the run page and control-chat page remain unverified (see above).
