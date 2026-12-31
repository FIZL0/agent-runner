"""F890f: Ollama and [models.providers] over ACP: their roles run on `opencode acp` (agent_runner/acp.py's
client), on local models and the repo's own providers only.

- The agent: `opencode` on PATH, else the one installed on demand under ~/.cache/agent-runner/opencode
  (`npm install --prefix ... opencode-ai`), run as `opencode acp`.
- The model: OpenCode's config is given whole in OPENCODE_CONFIG_CONTENT: one provider (ollama at
  OLLAMA_HOST or localhost:11434, or the [models.providers] entry, all OpenAI-compatible), `enabled_providers`
  set to it alone, and `model` = '<provider>/<model>'.
- Never OpenCode's own logins (its Claude, or third-party Antigravity plugins): its data dir (auth.json) is a
  private one under the cache, OPENCODE_CONFIG / plugin dirs are dropped, every *_API_KEY is dropped
  (acp.agent_env) and an own provider's key travels as AGENT_RUNNER_PROVIDER_KEY only.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess as sp
from pathlib import Path

PACKAGE = 'opencode-ai'
BIN = 'opencode'
KEY_VAR = 'AGENT_RUNNER_PROVIDER_KEY'  # not *_API_KEY, so acp.agent_env keeps it
OLLAMA = 'ollama'
# what would sign OpenCode in with something other than the provider named here
DROP_ENV = ('OPENCODE_CONFIG', 'OPENCODE_CONFIG_DIR', 'OPENCODE_CONFIG_CONTENT', 'ANTHROPIC_AUTH_TOKEN',
            'CLAUDE_CODE_OAUTH_TOKEN', 'GOOGLE_APPLICATION_CREDENTIALS', 'OPENROUTER_API_KEY', KEY_VAR)


def serves(provider: str, providers: dict | None = None) -> bool:
    """A model of `provider` runs through opencode acp: ollama, or one of the repo's [models.providers]."""
    return provider == OLLAMA or provider in (providers or {})


def cache() -> Path:
    return Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'agent-runner' / 'opencode'


def installed() -> str:
    if got := shutil.which(BIN):
        return got
    local = cache() / 'node_modules' / '.bin' / BIN
    return str(local) if local.exists() else ''


def install(timeout: float = 600) -> str:
    """Install opencode under the cache on demand; its path, or '' when npm is missing or fails."""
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


def argv() -> list[str]:
    exe = install()
    return [exe or BIN, 'acp']


def ollama_url(env: dict | None = None) -> str:
    host = (env if env is not None else os.environ).get('OLLAMA_HOST') or 'http://127.0.0.1:11434'
    if not host.startswith(('http://', 'https://')):
        host = 'http://' + host
    return host.rstrip('/') + '/v1'


def provider_table(provider: str, providers: dict | None = None, env: dict | None = None) -> dict:
    """The one provider OpenCode is given: its url (and key, by reference), OpenAI-compatible."""
    p = (providers or {}).get(provider) or {}
    url = ollama_url(env) if provider == OLLAMA else p['url'].rstrip('/')
    options = {'baseURL': url}
    if p.get('key_env'):
        options['apiKey'] = '{env:%s}' % KEY_VAR
    return {'npm': '@ai-sdk/openai-compatible', 'name': provider, 'options': options}


def config(provider: str, model: str, providers: dict | None = None, env: dict | None = None) -> dict:
    """OpenCode's whole config: this provider alone, its model the session's, nothing shared or autoupdated."""
    table = provider_table(provider, providers, env)
    if model:
        table['models'] = {model: {'name': model}}
    return {'$schema': 'https://opencode.ai/config.json', 'provider': {provider: table},
            'enabled_providers': [provider], 'model': f'{provider}/{model}' if model else None,
            'autoupdate': False, 'share': 'disabled', 'plugin': []}


def env(provider: str, model: str, providers: dict | None = None, base: dict | None = None) -> dict:
    """opencode's environment: its config, a private data dir (no OpenCode login), the own provider's key."""
    src = dict(os.environ if base is None else base)
    out = {k: v for k, v in src.items() if k.upper() not in DROP_ENV}
    cfg = config(provider, model, providers, src)
    if cfg['model'] is None:
        del cfg['model']
    out['OPENCODE_CONFIG_CONTENT'] = json.dumps(cfg)
    data = cache() / 'data'
    data.mkdir(parents=True, exist_ok=True)
    out['XDG_DATA_HOME'] = str(data)  # opencode's auth.json lives here: never the person's OpenCode logins
    conf = cache() / 'config'  # nor their ~/.config/opencode (its plugins: third-party Antigravity logins)
    conf.mkdir(parents=True, exist_ok=True)
    out['XDG_CONFIG_HOME'] = str(conf)
    out['OPENCODE_DISABLE_AUTOUPDATE'] = '1'
    key_env = ((providers or {}).get(provider) or {}).get('key_env')
    if key_env and src.get(key_env):
        out[KEY_VAR] = src[key_env]
    return out


def refusal(provider: str, providers: dict | None = None, base: dict | None = None) -> str:
    """Why a session cannot start ('' when it can)."""
    if not serves(provider, providers):
        return f'acp: {provider} is neither ollama nor one of [models.providers]'
    key_env = ((providers or {}).get(provider) or {}).get('key_env')
    if key_env and not (os.environ if base is None else base).get(key_env):
        return f'acp: {key_env} is not set; it holds the key of [models.providers.{provider}]'
    if not install():
        return 'acp: opencode is not installed here and npm could not install it (npm install -g opencode-ai)'
    return ''
