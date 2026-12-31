"""F890b: usage and limits of the plans ACP sessions run on, read like Claude's, and a quota error seen over ACP.

* Usage: Copilot's premium requests (`gh api --hostname <the Copilot CLI's host> /copilot_internal/user`, the
  login the Copilot CLI uses), Codex's rate limits (the newest `rate_limits` its ChatGPT-login sessions wrote under
  ~/.codex/sessions) and Antigravity's pools (`agy usage`). `rows()` gives them as the run page's usage rows
  ({'name', 'pct' used}), from a cache in <notes>/acp-usage.json that a background thread refreshes every
  REFRESH s, so a snapshot never waits on a CLI. A plan read as used up is marked capped (fallback.mark_capped)
  till its reset: new tasks on it hold, or start on the [models] fallback chain.
* A quota error over ACP (an error reply, or an error update, whose words read as a cap: fallback.CAP) is written
  to the session's transcript as Claude Code writes a usage-limit error (`write_cap`), so the reap's
  fallback_due / after_cap path marks the provider capped and goes on with the chain's next model, or waits for
  the reset. The session ends at once instead of waiting.
* A silent agent: a turn with no message from the agent for QUIET s (`wait_reply`) ends the session, which the run
  resumes as any cut-off session.
"""
from __future__ import annotations

import json
import os
import queue
import re
import subprocess as sp
import threading
import time
from datetime import datetime
from pathlib import Path

QUIET = 1800.0  # s a turn may go with no message at all from the agent before the session is ended
REFRESH = 600.0  # s between two reads of the plans' usage
CACHE = 'acp-usage.json'
_BUSY = threading.Lock()


class Silent(RuntimeError):
    """The agent sent nothing for QUIET s during a turn."""


# --- a quota error over ACP ----------------------------------------------------------------------------------------

def quota_text(text: str) -> str:
    """`text` cut to 200 characters when it reads as a usage cap or quota error; '' otherwise."""
    from agent_runner.fallback import CAP
    text = ' '.join(str(text or '').split())
    return text[:200] if text and CAP.search(text) else ''


def write_cap(t, text: str) -> None:
    """Write the quota error to transcript `t` (acp.Transcript) as Claude Code writes a usage-limit error, which
    fallback.cap_text reads at the reap."""
    t.write('assistant', {'id': 'msg_quota', 'type': 'message', 'role': 'assistant', 'model': '<synthetic>',
                          'content': [{'type': 'text', 'text': text}], 'stop_reason': 'stop_sequence'},
            isApiErrorMessage=True, error='rate_limit')


def wait_reply(q: queue.Queue, last, quiet: float = QUIET, step: float = 5.0):
    """The reply put on `q`, waiting as long as the agent says something at least every `quiet` s (`last()`: when
    it last did); Silent once it has said nothing for longer."""
    while True:
        left = quiet - (time.time() - last())
        if left <= 0:
            raise Silent(f'the agent sent nothing for {quiet:g} s')
        try:
            return q.get(timeout=min(step, left))
        except queue.Empty:
            continue


# --- each plan's usage -------------------------------------------------------------------------------------------

def copilot_host(home: Path | None = None) -> str:
    """The GitHub host the Copilot CLI is logged in to ('github.com' when it names none)."""
    try:
        raw = ((home or Path.home()) / '.copilot' / 'config.json').read_text(encoding='utf-8')
    except OSError:
        return 'github.com'
    m = re.search(r'"host"\s*:\s*"https?://([^"/]+)', raw)
    return m[1] if m else 'github.com'


def copilot_rows(d: dict) -> list[dict]:
    """Copilot's /copilot_internal/user answer as rows: premium requests used, in %, with what is left."""
    q = ((d or {}).get('quota_snapshots') or {}).get('premium_interactions') or {}
    if not isinstance(q, dict) or q.get('unlimited') or not isinstance(q.get('percent_remaining'), (int, float)):
        return []
    row = {'name': 'Copilot', 'pct': round(100 - q['percent_remaining']), 'provider': 'copilot',
           'left': int(next((q[k] for k in ('remaining', 'quota_remaining') if isinstance(q.get(k), (int, float))), 0)), 'of': int(q.get('entitlement') or 0),
           'resets': str(d.get('quota_reset_date') or ''), 'over': bool(q.get('overage_permitted'))}
    return [row]


def copilot_usage(timeout: float = 30) -> list[dict]:
    try:
        p = sp.run(['gh', 'api', '--hostname', copilot_host(), '/copilot_internal/user'], capture_output=True,
                   text=True, timeout=timeout)
        return copilot_rows(json.loads(p.stdout)) if p.returncode == 0 else []
    except (OSError, sp.SubprocessError, ValueError):
        return []


def codex_rows(limits: dict) -> list[dict]:
    """Codex's `rate_limits` ({'primary': {'used_percent', 'window_minutes', 'resets_at'}, 'secondary': …})."""
    out = []
    for k, w in (('primary', 'Codex session'), ('secondary', 'Codex week')):
        v = (limits or {}).get(k)
        if isinstance(v, dict) and isinstance(v.get('used_percent'), (int, float)):
            out.append({'name': w, 'pct': round(v['used_percent']), 'provider': 'codex',
                        'reset_at': v.get('resets_at') if isinstance(v.get('resets_at'), (int, float)) else None})
    return out


def codex_usage(home: Path | None = None) -> list[dict]:
    """The rate limits in the newest Codex session file that has them (the ChatGPT login's limits)."""
    root = (home or Path.home()) / '.codex' / 'sessions'
    try:
        files = sorted(root.rglob('*.jsonl'), key=lambda f: f.stat().st_mtime, reverse=True)[:5]
    except OSError:
        return []
    for f in files:
        try:
            lines = f.read_text(encoding='utf-8', errors='replace').splitlines()
        except OSError:
            continue
        for line in reversed(lines):
            if '"rate_limits"' not in line:
                continue
            try:
                p = json.loads(line).get('payload') or {}
            except (ValueError, AttributeError):
                continue
            if isinstance(p.get('rate_limits'), dict) and (rows := codex_rows(p['rate_limits'])):
                return rows
    return []


def agy_usage() -> list[dict]:
    from agent_runner import antigravity
    return [{'name': f'Antigravity {l.pool} {l.window}'.strip(), 'pct': 100 - l.left, 'provider': 'antigravity'}
            for l in antigravity.usage()]


def read_all() -> list[dict]:
    """Every plan's usage rows, read now (slow: it runs the CLIs)."""
    out = []
    for f in (copilot_usage, codex_usage, agy_usage):
        try:
            out += f()
        except Exception:  # noqa: BLE001 - one plan's failing read must not hide the others
            pass
    return out


def note_caps(rows: list[dict]) -> None:
    """A plan used up (100% with no overage) is marked capped till its reset, so new tasks hold or fall back."""
    from agent_runner import fallback
    for r in rows:
        if r.get('pct', 0) >= 100 and not r.get('over') and r.get('provider') in ('copilot', 'codex'):
            until = r.get('reset_at')
            if not until and r.get('resets'):
                try:
                    until = datetime.fromisoformat(r['resets']).timestamp()
                except ValueError:
                    until = None
            fallback.mark_capped(r['provider'], until)


def _cache(notes) -> Path:
    return Path(notes(CACHE)) if callable(notes) else Path(notes) / CACHE


def refresh(notes, reader=read_all) -> list[dict]:
    rows = reader()
    f = _cache(notes)
    try:
        f.write_text(json.dumps({'at': time.time(), 'rows': rows}), encoding='utf-8')
    except OSError:
        pass
    try:
        note_caps(rows)
    except Exception:  # noqa: BLE001
        pass
    return rows


def used_providers(c) -> set[str]:
    """The ACP plans this project's settings name: in [models] or [models] fallback."""
    names = [*((getattr(c, 'models', None) or {}).values()), *(getattr(c, 'fallback', None) or [])]
    return {str(m).partition(':')[0] for m in names if isinstance(m, str)} & {'copilot', 'codex', 'antigravity'}


def rows(notes=None, reader=read_all, wait: bool = False) -> list[dict]:
    """The cached rows ({'name', 'pct'}) for the run page; an old or missing cache is read again in the background
    (with `wait`, in the foreground). With no `notes`, only when the project's settings name an ACP plan."""
    if notes is None:
        from agent_runner import state
        c = getattr(state, 'C', None)
        notes = getattr(c, 'notes', None)
        if notes is None or not used_providers(c):
            return []
    try:
        d = json.loads(_cache(notes).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    if time.time() - float(d.get('at') or 0) >= REFRESH and not os.environ.get('AGENT_RUNNER_NO_ACP_USAGE'):
        if wait:
            return [{'name': r['name'], 'pct': r['pct']} for r in refresh(notes, reader)]
        if _BUSY.acquire(blocking=False):
            def go():
                try:
                    refresh(notes, reader)
                finally:
                    _BUSY.release()
            threading.Thread(target=go, daemon=True).start()
    return [{'name': r['name'], 'pct': r['pct']} for r in d.get('rows') or []
            if isinstance(r, dict) and isinstance(r.get('pct'), (int, float))]
