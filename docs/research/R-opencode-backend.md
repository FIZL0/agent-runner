# R212: OpenCode as the backend for every provider? (and T3 Code, Paseo)

Done 2026-12-30 on omarchy-corsairai, OpenCode 1.19.6 installed in /tmp (npm `opencode-ai`), with no
OpenCode login. T3 Code and Paseo were read from their repos and docs, not installed.

## Verdict

**No-go for OpenCode as the only provider. Go for OpenCode as one more agent CLI**, at most replacing the
direct model calls in `harness.mjs` for API-key and local providers (ollama, `[models.providers]`).

The better pattern is the one T3 Code and Paseo both use: run each vendor's **own** agent CLI on its **own**
login (Claude Code, Codex, Copilot CLI, agy, OpenCode, ...), which keeps every plan's usage and every vendor's
terms, and talk to them through one adapter. The Agent Client Protocol (ACP) is that adapter where it exists:
`copilot --acp` (installed here), `opencode acp`, `agy` (acp stdio server, R31), Claude through an ACP adapter.

## OpenCode: what was checked

| Need of the runner | OpenCode 1.19.6 | How checked |
|---|---|---|
| Claude on the Claude plan | **No.** The "Claude Pro/Max" sign-in title is still in the app's translations, but no Claude OAuth code is in the binary (`claude.ai/oauth` absent). Claude only by API key, billed per token. | strings of the binary |
| Codex on ChatGPT plan | Yes: "ChatGPT Pro/Plus (browser)" and "(headless)" logins built in | strings |
| Copilot, GitHub Enterprise | Copilot login built in; an Enterprise URL is handled for GitLab, Copilot GHE not confirmed | strings; not logged in |
| Antigravity plan | **Not built in** (only an "Open in Antigravity" editor button). Third-party plugin `opencode-antigravity-auth` 2.1.2: signs in with Antigravity's own OAuth client id, calls `cloudcode-pa.googleapis.com` with Antigravity's User-Agent, so **yes, it spends the Antigravity plan's quota** (its README lists Claude, Gemini Pro and Flash quotas). It also rotates several Google accounts. It poses as Antigravity: against Google's terms, account bans reported. | plugin source (npm pack) |
| Gemini, Vertex, ollama, 70+ API-key providers | Yes (models.dev catalogue) | `opencode models`, strings |
| Headless run | `opencode run --format json`, `opencode serve` (HTTP + SSE), `opencode acp` | `--help` |
| Resume a session | `--session ID`, `--continue`, `--fork`; `export`/`import` | `--help` |
| Tells into a running session | via `serve` (send a message to a session) | docs, not run |
| Git fence | Plugin hook `tool.execute.before` loads and fires events | ran: plugin loaded, 60+ events logged |
| ask / finish tools | Custom tools in `.opencode/tool/*.js` | written; never called (no model ran) |
| review / docs subagents | Agents with a model each, a Task tool | `--help` (`agent`), not run |
| Effort | `--variant` (high, max, minimal) | `--help` |
| Spend | `opencode stats`, cost per message | `--help` |
| Quota error, fallback | **Bad**: a quota error ("Free usage limit reached") is retried, and `opencode run` hung until our 90-300 s timeout, never exiting. The runner would need its own watchdog. | ran twice |
| Remote Control, claude.ai pages, Claude usage caps | No (Claude Code only) | - |
| Reads the person's `~/.claude/skills` | Yes, warns on duplicates with `~/.agents/skills` | logs |

## T3 Code and Paseo

Both are front ends (desktop, web, phone) that drive agent CLIs you installed, each on its own login:

- **T3 Code** (pingdotgg/t3code, MIT, `npx t3`): Codex, Claude Code, Antigravity, OpenCode, Copilot CLI, Pi,
  Kiro, Grok Build, any ACP agent. Threads, permissions, phone approvals. No task queue, gate or merge.
- **Paseo** (getpaseo/paseo, daemon + apps, `@getpaseo/server` 0.23.2): the same agents plus worktree per
  task, agents that start other agents, diff review and PR merge, CLI, TypeScript SDK and MCP server. The
  nearest thing to agent-runner; still no plan, test gate, Needs you or releases.

Neither is a backend agent-runner should sit on: each is an app of its own. What to take from them: **wrap
the vendor CLIs, don't replace them**; both list ACP as the catch-all.

## Not verified

- No model call through OpenCode ran: its free models refused this machine ("Free usage limit reached"), and
  there is no OpenCode login here. So ask, finish, the fence blocking a push, resume and subagents are unrun.
- The Antigravity plugin was read, not run: it needs a Google sign-in in a browser by the person.
- Copilot on GitHub Enterprise in OpenCode: not logged in.
- T3 Code and Paseo: docs only.
