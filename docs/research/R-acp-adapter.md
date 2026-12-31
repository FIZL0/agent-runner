# R214: ACP as the one session adapter, on each provider's plan

Done 2026-12-30 on omarchy-corsairai with a small ACP client (stdio JSON-RPC: initialize, session/new,
session/prompt; it denies any permission request that holds `git push` and allows the rest). The person's rule:
**every provider runs on the account's plan usage, never billed per request**.

## Verdict

**Go, for every provider but Claude; Claude stays on Claude Code.** ACP gives one way to start, prompt, fence,
resume and read spend for Copilot, Codex, Antigravity and OpenCode, each on its own CLI and its own plan login.
Claude also ran through ACP on the Max plan (below), but on Claude Code it keeps Remote Control, claude.ai pages
and the usage-limit events the runner reads, so moving it buys nothing. ACP would replace the harness loop
(`harness.mjs`) and the separate `agy` path.

## What ran

| Provider (agent) | Plan usage, not per request | Ran here | Git fence | Resume, tells | Spend |
|---|---|---|---|---|---|
| Claude (`@agentclientprotocol/claude-agent-acp` 0.120.1, Claude Agent SDK) | **Yes**: auth status said `plan: max` ("Claude Ultra"), no API key in the environment | Yes: wrote the file, ran the push | No permission request was sent (Claude Code's own settings allowed Bash); the fence would stay the Claude Code hook it is today | `loadSession`, `resume`, `fork`, `promptQueueing: true` | tokens per model in the result |
| Copilot (`copilot --acp`, CLI 1.0.129) | **Yes**: the GitHub Enterprise login (shs.ghe.com) of the Copilot CLI; premium requests count against the seat's monthly allowance | Yes | **Works**: one permission request for `printf … && git push origin main`; the client denied it and the agent said so | `loadSession`, `list`, `close` | tokens in the result |
| Codex (`@zed-industries/codex-acp` 0.16.0) | **Yes**: offers "Login with ChatGPT (requires a paid ChatGPT subscription)" beside two API-key options; the runner must pick only the ChatGPT one | No: `codex login status` says not logged in, so session/new answered "Authentication required" | not run | not run | not run |
| Antigravity (`agy acp`, per R31) | **Yes**: Google account only, no API key exists; `agy usage` gives the plan's pools | No: agy is not installed on this machine | not run | not run | `agy usage` |
| OpenCode (`opencode acp`, 1.19.6, R212) | Only on its plan logins (Copilot, ChatGPT); its Claude is API key only, and its Antigravity login is a third-party plugin against Google's terms | No: no login | not run | not run | not run |

## What the runner would need

- One ACP session kind in place of the harness loop: start the agent's command, send the brief as the first
  prompt, `plan tell` as the next prompt, resume by session id, spend from each result's usage.
- The git fence as the answer to `session/request_permission` (shown with Copilot); for agents that ask for no
  permission in a mode, start them in a mode that asks.
- `ask` and `finish` stay runner commands the agent runs in its shell, as now.
- Logins stay each CLI's own (`copilot login`, `codex login`, `agy login`); the runner refuses an API-key auth
  method so nothing is billed per request.
- Quota errors: not seen in any run; how each agent reports its limit over ACP is still to check.

## Not verified

- Codex, Antigravity and OpenCode over ACP: no login, or not installed, here.
- A quota or usage-limit error over ACP, for any agent.
- A long task (tens of tool calls) over ACP; only one-turn prompts ran.
- Whether Anthropic's terms allow the Claude Agent SDK on a Max login in an orchestrator; moot while Claude stays on Claude Code.
