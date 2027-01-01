"""F890h: Claude over ACP: claude roles run on @agentclientprotocol/claude-agent-acp (agent_runner/acp.py's client)
in place of `claude -p`, signed in with the person's Claude plan login (Max/Pro) only, while `[run] acp_claude`
is on.

- The agent: `claude-agent-acp` on PATH, else `npx -y @agentclientprotocol/claude-agent-acp`. It runs the
  Claude Code SDK, so the user's and project's settings (skills, hooks, subagents) load as in `claude`.
- The model: a tier or id (`opus`, `claude:opus`) goes in as ANTHROPIC_MODEL.
- The login: Claude Code's own (~/.claude/.credentials.json, or CLAUDE_CONFIG_DIR's). ANTHROPIC_API_KEY,
  ANTHROPIC_AUTH_TOKEN and the Bedrock / Vertex switches never reach the agent (env()), and its API-key auth
  methods are refused (acp.plan_methods).
- Plan usage limits and resets keep coming from Claude's usage endpoint, read with the same login, as before.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

PROVIDER = 'claude'
PACKAGE = '@agentclientprotocol/claude-agent-acp'
BIN = 'claude-agent-acp'
# what signs Claude in with something other than the person's plan login
NOT_PLAN_ENV = ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX',
                'ANTHROPIC_BEDROCK_BASE_URL', 'ANTHROPIC_VERTEX_PROJECT_ID', 'ANTHROPIC_BASE_URL')


def is_claude(model: str) -> bool:
    """`model` is a Claude one: no provider prefix, or `claude:`."""
    m = model or ''
    return bool(m) and (':' not in m or m.partition(':')[0] == PROVIDER)


def model_id(model: str) -> str:
    return model.partition(':')[2] if model.startswith(PROVIDER + ':') else model


def argv(model: str = '') -> list[str]:
    """The agent's ACP command (the model goes in env())."""
    if got := shutil.which(BIN):
        return [got]
    return [shutil.which('npx') or 'npx', '-y', PACKAGE]


def env(model: str = '', base: dict | None = None) -> dict:
    """The agent's environment: no API key or cloud switch, the model as ANTHROPIC_MODEL."""
    src = dict(os.environ if base is None else base)
    out = {k: v for k, v in src.items() if k.upper() not in NOT_PLAN_ENV}
    if model:
        out['ANTHROPIC_MODEL'] = model_id(model)
    return out


def ask_mode(c, agent_sid: str) -> None:
    """Put the session in Claude Code's `default` permission mode: claude-agent-acp starts in `auto` (or the
    user's defaultMode), which lets tool calls by with no session/request_permission, so the git fence never saw
    them (a live `git push` went through). In `default` every edit and command asks, and the fence answers."""
    try:
        c.call('session/set_mode', {'sessionId': agent_sid, 'modeId': 'default'}, timeout=60)
    except RuntimeError as e:
        c.t.note(f'acp: could not set the permission mode to default ({e})')


def credentials() -> Path:
    return Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / '.credentials.json'


def refusal(logged_in=None) -> str:
    """Why a claude ACP session cannot start ('' when it can): an agent to run and a plan login."""
    if not (shutil.which(BIN) or shutil.which('npx')):
        return 'acp: neither claude-agent-acp nor npx is installed here'
    if not (logged_in or (lambda: credentials().exists()))():
        return 'acp: Claude is not signed in with a plan; run `claude` and /login with your Claude account'
    return ''
