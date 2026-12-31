"""F890d: Codex over ACP: codex roles run on @zed-industries/codex-acp (agent_runner/acp.py's client), signed in
with the person's ChatGPT login only.

- The agent: `codex-acp` on PATH, else the one installed on demand under ~/.cache/agent-runner/codex-acp
  (`npm install --prefix`), else `npx -y @zed-industries/codex-acp`. The model goes on as `-c model="<name>"`.
- The login: Codex's own (`codex login`, its ~/.codex/auth.json). Only a ChatGPT login is used: an auth.json signed
  in with an API key is refused, as are the agent's API-key auth methods (acp.api_key_method: `codex-api-key`,
  `openai-api-key`) and the CODEX_API_KEY / OPENAI_API_KEY variables (acp.agent_env drops every *_API_KEY).
- The run page's provider login sheet runs `codex login --device-auth` for codex while [run] acp is on.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess as sp
from pathlib import Path

PACKAGE = '@zed-industries/codex-acp'
BIN = 'codex-acp'
LOGIN = ['login', '--device-auth']  # a URL and a code: works in the run page's terminal, with no browser here


def home() -> Path:
    return Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')


def cache() -> Path:
    return Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'agent-runner' / 'codex-acp'


def installed() -> str:
    """The codex-acp to run: on PATH, or the one installed here before; '' when neither."""
    if got := shutil.which(BIN):
        return got
    local = cache() / 'node_modules' / '.bin' / BIN
    return str(local) if local.exists() else ''


def install(timeout: float = 600) -> str:
    """Install codex-acp under the cache on demand; its path, or '' when npm is missing or fails."""
    if got := installed():
        return got
    npm = shutil.which('npm')
    if not npm:
        return ''
    cache().mkdir(parents=True, exist_ok=True)
    try:
        sp.run([npm, 'install', '--prefix', str(cache()), '--no-fund', '--no-audit', PACKAGE],
               stdout=sp.DEVNULL, stderr=sp.DEVNULL, timeout=timeout, check=False)
    except (OSError, sp.TimeoutExpired):
        return ''
    return installed()


def argv(model_name: str = '') -> list[str]:
    """The agent's ACP command, installing codex-acp when it is missing."""
    exe = install()
    base = [exe] if exe else [shutil.which('npx') or 'npx', '-y', PACKAGE]
    return base + (['-c', f'model={json.dumps(model_name)}'] if model_name else [])


def auth_mode(auth_file: Path | None = None) -> str:
    """How Codex is signed in: 'chatgpt', 'apikey', or '' (not signed in)."""
    try:
        got = json.loads((auth_file or home() / 'auth.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return ''
    if not isinstance(got, dict):
        return ''
    mode = str(got.get('auth_mode') or '').lower()
    if mode in ('chatgpt', 'apikey'):
        return mode
    if got.get('tokens'):
        return 'chatgpt'
    return 'apikey' if got.get('OPENAI_API_KEY') else ''


def refusal(auth_file: Path | None = None) -> str:
    """Why a codex session cannot start ('' when it can): only a ChatGPT login signs it in."""
    mode = auth_mode(auth_file)
    if mode == 'chatgpt':
        return ''
    if mode == 'apikey':
        return 'acp: Codex is signed in with an API key; sign in with ChatGPT instead (codex login --device-auth)'
    return 'acp: Codex is not signed in; sign in with ChatGPT (codex login --device-auth, or the run page\'s login)'


def login_argv() -> list[str]:
    """What the run page's codex login terminal runs: Codex's own ChatGPT login."""
    return [shutil.which('codex') or 'codex', *LOGIN]
