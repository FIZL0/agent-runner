"""F890e: Antigravity over ACP: antigravity roles run on `agy acp` (agent_runner/acp.py's client) in place of
`agy -p`, signed in with the person's Google login only. agent_runner/antigravity.py keeps the login check
(`agy login --status`), the model names and the usage limits.

- The agent: `agy acp` in the worktree; the model goes on as `--model <id>` (antigravity.model_id: a tier name
  or `antigravity:<id>`).
- The login: Google's only. A session refuses to start when agy is missing or `agy login --status` fails; the
  agent's API-key and Vertex AI auth methods are refused (`acp.api_key_method`, `vertex_method`), and its
  environment drops every *_API_KEY (acp.agent_env) and the Vertex / service-account variables (env()).
"""
from __future__ import annotations

import os
import re

from agent_runner import antigravity

PROVIDER = antigravity.PROVIDER
VERTEX = re.compile(r'vertex|service[\s_-]?account|gcloud|adc', re.I)
# what signs agy in with something other than the person's Google login
NOT_GOOGLE_ENV = ('GOOGLE_APPLICATION_CREDENTIALS', 'GOOGLE_GENAI_USE_VERTEXAI', 'GOOGLE_CLOUD_PROJECT',
                  'GOOGLE_CLOUD_LOCATION', 'GEMINI_API_KEY', 'GOOGLE_API_KEY')


def argv(model: str = '') -> list[str]:
    """The agent's ACP command."""
    cmd = [antigravity.exe() or antigravity.BIN, 'acp']
    return cmd + (['--model', antigravity.model_id(model)] if model else [])


def vertex_method(m: dict) -> bool:
    """An auth method that signs in through Vertex AI or a service account, not the Google login."""
    return bool(VERTEX.search(' '.join(str(m.get(k) or '') for k in ('id', 'name', 'description'))))


def google_methods(methods: list) -> list:
    from agent_runner import acp
    return [m for m in acp.plan_methods(methods) if not vertex_method(m)]


def env(base: dict | None = None) -> dict:
    """agy's environment: nothing in it that signs in other than the Google login."""
    src = dict(os.environ if base is None else base)
    return {k: v for k, v in src.items() if k.upper() not in NOT_GOOGLE_ENV}


def refusal(logged_in=None) -> str:
    """Why an antigravity session cannot start ('' when it can): agy installed and signed in with Google."""
    if not antigravity.exe():
        return 'acp: agy (Antigravity) is not installed here'
    if not (logged_in or antigravity.logged_in)():
        return 'acp: Antigravity is not signed in; sign in with Google (agy login)'
    return ''
