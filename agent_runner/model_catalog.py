"""F882: each provider's models, fetched live and cached on this machine for a day.

copilot and codex through their OpenAI-style models endpoint (the login in Pi's auth.json), gemini through
models.list (its API key), ollama through /api/tags, antigravity through `agy models`. Offline, logged out or
any failure: the built-in config.TIERS ids stand (`models` gives them, `tiers` leaves them as they are).

The tier rule: opus, sonnet and haiku each mean the newest live model of the family of the built-in id, the id
with its version numbers taken out ('claude-opus-5.5' -> family 'claude-opus', version (5, 5)), so a new
version is picked up without naming it here.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

DAY = 24 * 3600
LISTED = ('copilot', 'codex', 'gemini', 'ollama', 'antigravity')
URLS = {
    'copilot': 'https://api.githubcopilot.com/models',
    'codex': 'https://chatgpt.com/backend-api/codex/models?client_version=1.0.0',
    'gemini': 'https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000',
}
_VERSION = re.compile(r'^\d{1,3}(\.\d+)*$')  # a date part ('0613', '20250514') is not a version
_DATE = re.compile(r'^\d{4,8}$')
RETRY = 3600  # a failed fetch is tried again after an hour, not on every page load
_tried: dict[str, float] = {}
_lock = threading.Lock()
_going: set[str] = set()


def cache_file() -> Path:
    """This machine's cache of fetched lists: ~/.cache/agent-runner/models.json (XDG_CACHE_HOME)."""
    return Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'agent-runner' / 'models.json'


def _read_cache() -> dict:
    try:
        d = json.loads(cache_file().read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_cache(provider: str, ids: list[str], now: float) -> None:
    with _lock:
        d = _read_cache()
        d[provider] = {'at': now, 'models': ids}
        f = cache_file()
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_suffix('.tmp')
            tmp.write_text(json.dumps(d, indent=1), encoding='utf-8')
            tmp.replace(f)
        except OSError:
            pass


def _get_json(url: str, headers: dict | None = None, timeout: float = 10) -> object:
    req = urllib.request.Request(url, headers={'Accept': 'application/json', **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _cred(pid: str) -> dict:
    from agent_runner import login
    c = login.stored().get(pid)
    return c if isinstance(c, dict) else {}


def _token(c: dict) -> str:
    return str(c.get('access') or c.get('key') or c.get('apiKey') or '')


def _ids(data: object, key: str = 'data', field: str = 'id') -> list[str]:
    items = data.get(key) if isinstance(data, dict) else data
    out = []
    for m in items if isinstance(items, list) else []:
        v = m.get(field) if isinstance(m, dict) else m
        if isinstance(v, str) and v and v not in out:
            out.append(v)
    return out


def fetch(provider: str, get=_get_json, run=subprocess.run, env=None, cred=_cred) -> list[str]:
    """The live model ids of `provider`; raises (OSError, ValueError, ...) or gives [] when it cannot list them."""
    env = os.environ if env is None else env
    if provider == 'copilot':
        tok = _token(cred('github-copilot'))
        if not tok:
            return []
        data = get(URLS['copilot'], {'Authorization': f'Bearer {tok}', 'Copilot-Integration-Id': 'vscode-chat'})
        return _ids(data)
    if provider == 'codex':
        c = cred('openai-codex')
        tok = _token(c)
        if not tok:
            return []
        h = {'Authorization': f'Bearer {tok}'}
        if c.get('accountId'):
            h['chatgpt-account-id'] = str(c['accountId'])
        data = get(URLS['codex'], h)
        return _ids(data, 'models', 'slug') or _ids(data)
    if provider == 'gemini':
        key = _token(cred('google')) or env.get('GEMINI_API_KEY', '')
        if not key:
            return []
        data = get(URLS['gemini'], {'x-goog-api-key': key})
        return [n.removeprefix('models/') for n in _ids(data, 'models', 'name')]
    if provider == 'ollama':
        host = env.get('OLLAMA_HOST') or 'http://localhost:11434'
        if '://' not in host:
            host = f'http://{host}'
        return _ids(get(urllib.parse.urljoin(host.rstrip('/') + '/', 'api/tags')), 'models', 'name')
    if provider == 'antigravity':
        from agent_runner import antigravity
        if not antigravity.exe():
            return []
        p = run([antigravity.exe(), 'models'], capture_output=True, text=True, timeout=30)
        if p.returncode != 0:
            return []
        out = []
        for line in p.stdout.splitlines():
            first = line.split('\t')[0].split()[0] if line.strip() else ''
            if first and re.fullmatch(r'[\w.\-:/]+', first) and ('-' in first or any(ch.isdigit() for ch in first)) and first not in out:
                out.append(first)
        return out
    return []


def refresh(provider: str, now: float | None = None, **kw) -> list[str] | None:
    """Fetch `provider`'s list and cache it; None (cache left as it was) when the fetch fails or lists none."""
    try:
        ids = fetch(provider, **kw)
    except Exception:  # offline, logged out, a changed endpoint: the cached or built-in list stands
        return None
    if not ids:
        return None
    _write_cache(provider, ids, time.time() if now is None else now)
    return ids


def cached(provider: str, now: float | None = None) -> tuple[list[str], bool]:
    """(the cached ids, still fresh: under a day old)."""
    e = _read_cache().get(provider)
    if not isinstance(e, dict) or not isinstance(e.get('models'), list):
        return [], False
    now = time.time() if now is None else now
    return [m for m in e['models'] if isinstance(m, str)], now - float(e.get('at') or 0) < DAY


def refresh_soon(provider: str) -> None:
    """Refresh a stale list in a thread of its own, once at a time per provider; never waits."""
    if provider not in LISTED or cached(provider)[1]:
        return
    with _lock:
        if provider in _going or time.time() - _tried.get(provider, 0) < RETRY:
            return
        _going.add(provider)
        _tried[provider] = time.time()

    def go():
        try:
            refresh(provider)
        finally:
            with _lock:
                _going.discard(provider)
    threading.Thread(target=go, daemon=True, name=f'models-{provider}').start()


def models(provider: str, fetch_stale: bool = False) -> list[str]:
    """`provider`'s models: the cached live list (fetched now when stale and `fetch_stale`), else its TIERS ids."""
    from agent_runner.config import TIERS
    ids, fresh = cached(provider)
    if not fresh and fetch_stale and provider in LISTED:
        ids = refresh(provider) or ids
    return ids or list(dict.fromkeys(TIERS.get(provider, {}).values()))


def family(model_id: str) -> tuple[str, tuple[int, ...]]:
    """('claude-opus', (5, 5)) for 'claude-opus-5.5': the id without its version (and date) parts, and the
    version."""
    fam, ver = [], []
    for part in re.split(r'[-_]', re.sub(r'[-_]\d{4,8}([-_]\d{2}){0,2}$', '', model_id)):
        if _DATE.match(part):
            continue
        if _VERSION.match(part):
            ver += [int(x) for x in part.split('.')]
        else:
            fam.append(part)
    return '-'.join(fam), tuple(ver)


def newest(base: str, ids: list[str]) -> str:
    """The newest of `ids` in `base`'s family (highest version; a dated or longer id loses a tie to the plain
    one), else `base`; never one older than `base` (the built-in id stands then)."""
    fam, ver = family(base)
    same = [m for m in ids if family(m)[0] == fam]
    if not same:
        return base
    best = max(same, key=lambda m: (family(m)[1], -len(m)))
    return best if family(best)[1] >= ver else base


def tiers(base: dict[str, dict[str, str]], lists: dict[str, list[str]] | None = None) -> dict[str, dict[str, str]]:
    """`base` (config.TIERS) with each tier moved to the newest live model of its family; `lists` defaults to
    the cached lists (stale ones too: a day-old list beats none); no network."""
    if lists is None:
        lists = {p: cached(p)[0] for p in base}
    return {p: {t: newest(m, lists.get(p) or []) for t, m in t_.items()} for p, t_ in base.items()}
