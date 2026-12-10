"""Watching the Claude usage caps and login: the kept reading, the fetch with its lock and backoff (split out of watch.py, C93)."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from agent_runner import claude_use, plat
from agent_runner.slots import remote_off_why
from agent_runner.state import C


_account = [-1e9, None]
_account_login = ['']  # B848a: the login _account[1] was read for


def usage_login() -> str:
    """B848a: which Claude login the kept usage reading belongs to: the account's uuid from Claude Code's config
    (a hash of it, never a token), '' when it cannot be told."""
    import hashlib
    cfg = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home()) / '.claude.json'
    try:
        uid = json.loads(cfg.read_text(encoding='utf-8'))['oauthAccount']['accountUuid']
    except (OSError, ValueError, KeyError, TypeError):
        return ''
    return hashlib.sha256(str(uid).encode()).hexdigest()[:16] if uid else ''


def usage_file(login: str) -> Path:
    """B848a: where this machine keeps the last good usage reading of one login, outside any project."""
    base = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state')
    return base / 'agent-runner' / f'usage-{login}.json'


def _resets_passed(w, now: float) -> bool:
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(w['resets_at']).replace('Z', '+00:00')).timestamp() <= now
    except (TypeError, KeyError, ValueError):
        return False


def kept_usage(now: float | None = None) -> dict | None:
    """B848a: the last good usage reading kept for the current login, its windows whose resets_at has passed
    dropped; None when there is none (or the login cannot be told)."""
    login = usage_login()
    if not login:
        return None
    try:
        got = json.loads(usage_file(login).read_text(encoding='utf-8'))['usage']
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not isinstance(got, dict):
        return None
    return live_windows(got, now)


def live_windows(got, now: float | None = None) -> dict | None:
    """B848a: a reading without its windows whose resets_at has passed; None when nothing is left."""
    if not isinstance(got, dict):
        return None
    now = time.time() if now is None else now
    got = {k: v for k, v in got.items() if not (isinstance(v, dict) and _resets_passed(v, now))}
    return got or None


def keep_usage(got: dict) -> None:
    """B848a: store a good reading for the current login, written atomically."""
    login = usage_login()
    if not login:
        return
    f = usage_file(login)
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f'{f.name}.{os.getpid()}.tmp')
        tmp.write_text(json.dumps({'at': time.time(), 'usage': got}), encoding='utf-8')
        os.replace(tmp, f)
    except OSError:
        pass


def known_usage() -> dict | None:
    """B848a: the usage the cap reads with no fetch: this process's last reading, else the kept one."""
    if isinstance(_account[1], dict) and _account_login[0] == usage_login():
        return live_windows(_account[1])
    return kept_usage()


USAGE_EVERY = 300  # s: at most one usage fetch per machine this often (B848b)
USAGE_BACKOFF_MAX = 4 * 3600  # s: the longest wait after repeated 429s


def usage_fetch_file() -> Path:
    """B848b: the machine's usage fetch state (last attempt, next allowed, failures in a row), shared by all runs."""
    return usage_file('x').with_name('usage-fetch.json')


def usage_lock(path: Path, wait: float = 30.0):
    """Wait (up to `wait` s) for the exclusive lock on `path`, on every platform (plat.lock); the open
    file holds it, or None when it could not be had: the fetch then goes on without it."""
    end = time.monotonic() + wait
    while True:
        try:
            if (f := plat.lock(path)) or time.monotonic() >= end:
                return f
        except OSError:
            return None
        time.sleep(0.1)


def usage_backoff(fails: int, retry_after: float | None) -> float:
    """B848b: how long to wait after the `fails`-th 429 in a row; Retry-After 0 (or none) counts as none."""
    wait = min(USAGE_EVERY * 2 ** max(fails - 1, 0), USAGE_BACKOFF_MAX)
    return max(wait, retry_after or 0)


def _fetch_usage() -> dict:
    import urllib.request
    tok = json.load(open(os.path.expanduser('~/.claude/.credentials.json')))['claudeAiOauth']['accessToken']
    req = urllib.request.Request('https://api.anthropic.com/api/oauth/usage',
                                 headers={'Authorization': f'Bearer {tok}', 'anthropic-beta': 'oauth-2025-04-20'})
    got = json.load(urllib.request.urlopen(req, timeout=10))
    if not isinstance(got, dict):
        raise ValueError
    return got


def account_usage() -> dict | None:
    """The account's usage from the endpoint Claude Code's `/usage` reads (the local login's OAuth token; costs
    no tokens). B848b: one fetch per machine at most every USAGE_EVERY s, under a lock shared by all runs and
    Runner Home, with backoff after 429s, the state kept on disk; others read the kept reading. A failed fetch
    keeps the last good reading (B848a); None when there never was one: "don't cap"."""
    if time.time() - _account[0] < USAGE_EVERY:
        return _account[1]
    import urllib.error
    sf = usage_fetch_file()
    try:
        sf.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    lock = usage_lock(sf.with_name('usage-fetch.lock'))
    try:
        try:
            st = json.loads(sf.read_text(encoding='utf-8'))
            st = st if isinstance(st, dict) else {}
        except (OSError, ValueError):
            st = {}
        now = time.time()
        if st.get('login') != usage_login():  # another login: its own fetch, not the old one's backoff
            st = {'login': usage_login()}
        if now < float(st.get('next') or 0):
            _account[1], _account_login[0] = known_usage_disk(), usage_login()
        else:
            st['at'] = now
            try:
                got = _fetch_usage()
                _account[1], _account_login[0] = got, usage_login()
                keep_usage(got)
                st['fails'], st['next'] = 0, now + USAGE_EVERY
            except Exception as e:
                if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                    st['fails'] = int(st.get('fails') or 0) + 1
                    try:
                        ra = float((e.headers or {}).get('Retry-After') or 0)
                    except (TypeError, ValueError):
                        ra = 0
                    st['next'] = now + usage_backoff(st['fails'], ra)
                else:
                    st['next'] = now + USAGE_EVERY
                _account[1] = known_usage()  # the last good reading: this process's, else the kept one
                _account_login[0] = usage_login()
            try:
                tmp = sf.with_name(f'{sf.name}.{os.getpid()}.tmp')
                tmp.write_text(json.dumps(st), encoding='utf-8')
                os.replace(tmp, sf)
            except OSError:
                pass
    finally:
        if lock:
            lock.close()
    _account[0] = time.time()
    return _account[1]


_login_usage: dict[str, list] = {}  # F514: {config dir: [read at, reading]} of the other logins, in this process


def config_login(cfg: str) -> str:
    """F514: `usage_login` of the Claude login kept in config dir `cfg`, '' when it cannot be told (read from that
    dir alone, the process's environment untouched)."""
    import hashlib
    try:
        uid = json.loads((Path(cfg) / '.claude.json').read_text(encoding='utf-8'))['oauthAccount']['accountUuid']
    except (OSError, ValueError, KeyError, TypeError):
        return ''
    return hashlib.sha256(str(uid).encode()).hexdigest()[:16] if uid else ''


def _fetch_login_usage(cfg: str) -> dict:
    import urllib.request
    tok = json.loads((Path(cfg) / '.credentials.json').read_text(encoding='utf-8'))['claudeAiOauth']['accessToken']
    req = urllib.request.Request('https://api.anthropic.com/api/oauth/usage',
                                 headers={'Authorization': f'Bearer {tok}', 'anthropic-beta': 'oauth-2025-04-20'})
    got = json.load(urllib.request.urlopen(req, timeout=10))
    if not isinstance(got, dict):
        raise ValueError
    return got


def login_usage(cfg: str) -> dict | None:
    """F514: the usage of the Claude login whose credentials are in config dir `cfg` ('' the default login:
    `account_usage`). As `account_usage`: one fetch per login per machine at most every USAGE_EVERY s, under a lock,
    backoff after 429s, the last good reading kept on disk (`usage_file`); None when there never was one."""
    if not cfg:
        return account_usage()
    login = config_login(cfg)
    if not login:
        return None
    had = _login_usage.get(cfg)
    if had and time.time() - had[0] < USAGE_EVERY:
        return had[1]
    import urllib.error
    sf = usage_fetch_file().with_name(f'usage-fetch-{login}.json')
    kept = usage_file(login)

    def disk() -> dict | None:
        try:
            return live_windows(json.loads(kept.read_text(encoding='utf-8'))['usage'])
        except (OSError, ValueError, KeyError, TypeError):
            return live_windows(had[1]) if had else None
    try:
        sf.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    lock = usage_lock(sf.with_name(f'usage-fetch-{login}.lock'))
    got = None
    try:
        try:
            st = json.loads(sf.read_text(encoding='utf-8'))
            st = st if isinstance(st, dict) else {}
        except (OSError, ValueError):
            st = {}
        now = time.time()
        if now < float(st.get('next') or 0):
            got = disk()
        else:
            st['at'] = now
            try:
                got = _fetch_login_usage(cfg)
                st['fails'], st['next'] = 0, now + USAGE_EVERY
                try:
                    tmp = kept.with_name(f'{kept.name}.{os.getpid()}.tmp')
                    tmp.write_text(json.dumps({'at': now, 'usage': got}), encoding='utf-8')
                    os.replace(tmp, kept)
                except OSError:
                    pass
            except Exception as e:
                if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                    st['fails'] = int(st.get('fails') or 0) + 1
                    try:
                        ra = float((e.headers or {}).get('Retry-After') or 0)
                    except (TypeError, ValueError):
                        ra = 0
                    st['next'] = now + usage_backoff(st['fails'], ra)
                else:
                    st['next'] = now + USAGE_EVERY
                got = disk()
            try:
                tmp = sf.with_name(f'{sf.name}.{os.getpid()}.tmp')
                tmp.write_text(json.dumps(st), encoding='utf-8')
                os.replace(tmp, sf)
            except OSError:
                pass
    finally:
        if lock:
            lock.close()
    _login_usage[cfg] = [time.time(), got]
    return got


def known_usage_disk() -> dict | None:
    """B848b: the kept reading (another process may have fetched it), else this process's."""
    return kept_usage() or known_usage()


LOGIN_CMD = 'claude auth login'  # F126: what renews the Claude login
LOGIN_WARN = 3 * 86400  # s before its end that the Claude login is warned about


def own_claude_login(agent: str = 'claude') -> bool:
    """F126: do sessions run on the claude.ai login Claude Code keeps on this machine? Not with another agent, an
    API key or token, another provider or base URL, or an apiKeyHelper: there is no login to renew then."""
    from agent_runner.config import user_settings_file
    if agent != 'claude' or os.environ.get('CLAUDE_CODE_OAUTH_TOKEN') or remote_off_why(dialog=False):
        return False
    try:
        return not json.loads(user_settings_file().read_text(encoding='utf-8')).get('apiKeyHelper')
    except (OSError, ValueError, AttributeError):
        return True


def claude_login(now: float | None = None, path: Path | None = None, agent: str = 'claude') -> str:
    """F126: what to say about the Claude login when it ends in under 3 days, has ended, or is missing; '' when it
    is fine or cannot be told. Read from Claude Code's credentials file (`path`): refreshTokenExpiresAt, not
    expiresAt, which is the access token's and renewed by itself. On macOS the login is in the Keychain, so a
    missing file says nothing; a login with no refreshTokenExpiresAt (an older Claude Code's) neither."""
    if not own_claude_login(agent):
        return ''
    path = path or Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / '.credentials.json'
    missing = '' if sys.platform == 'darwin' else 'No Claude login: log in'
    try:
        oauth = json.loads(path.read_text(encoding='utf-8'))['claudeAiOauth']
        has_token = bool(oauth.get('refreshToken'))
    except FileNotFoundError:
        return missing
    except OSError:  # there, but not readable now
        return ''
    except (ValueError, KeyError, TypeError, AttributeError):
        return missing
    if not has_token:
        return missing
    ends = oauth.get('refreshTokenExpiresAt')
    if not isinstance(ends, (int, float)) or isinstance(ends, bool):
        return ''
    left = ends / 1000 - (time.time() if now is None else now)
    if left <= 0:
        return 'Claude login has expired: log in again'
    if left >= LOGIN_WARN:
        return ''
    n, unit = (int(left // 86400), 'day') if left >= 86400 else (int(left // 3600), 'hour')
    return f'Claude login expires in {f"{n} {unit}" + ("s" if n != 1 else "") if n else "under 1 hour"}: log in again'


def claude_login_line() -> str:
    """F126: `claude_login` and the command that renews it, as `status` and the TUI say it; '' when it is fine, or no role
    runs on it (F406h)."""
    from agent_runner import state  # the config loaded now, not the one bound when this module was imported
    c = C if C is not None else state.C
    said = claude_login(agent=c.run['agent']) if c is not None and claude_use.uses(c) else ''
    return f'{said} ({LOGIN_CMD})' if said else ''


def usage_pct(name: str) -> float | None:
    """One window's usage %: 'seven_day' or 'five_hour' (the session limit). None when it cannot be read."""
    try:
        return account_usage()[name]['utilization']
    except (TypeError, KeyError):
        return None


def weekly() -> float | None:
    """The account's 7-day usage %, or None."""
    return usage_pct('seven_day')

