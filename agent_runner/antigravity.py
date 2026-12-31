"""F750: the Antigravity CLI (`agy`) as a session provider (docs/research/R31-antigravity-provider.md).

Antigravity is an agent CLI with its own tools and loop, so it runs like the Claude CLI does, not through the
harness loop: `agy -p --output-format stream-json` in the worktree, the brief on stdin's place as the prompt.
Its login is checked with `agy login --status` (exit 0 signed in), and its limits read from `agy usage`.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

PROVIDER = 'antigravity'
BIN = 'agy'
# the claude tier names a bare role value may use, and the agy model each means
TIERS = {'opus': 'gemini-4-hydrogen-high', 'sonnet': 'gemini-4-neon-medium', 'haiku': 'gemini-4-carbon-low'}


def exe() -> str:
    return shutil.which(BIN) or ''


def model_id(model: str) -> str:
    """'antigravity:<id>' or a bare id or a tier name -> the id agy takes."""
    head, sep, rest = (model or '').partition(':')
    name = rest if sep and head == PROVIDER else model
    return TIERS.get(name, name)


def command(prompt: str, model: str = '', effort: str = '') -> list[str]:
    cmd = [exe() or BIN, '-p', prompt, '--output-format', 'stream-json', '--dangerously-skip-permissions']
    if model:
        cmd += ['--model', model_id(model)]
    if effort:
        cmd += ['--effort', effort]
    return cmd


def logged_in(timeout: float = 30) -> bool:
    """`agy login --status` exits 0 when signed in; no agy, or any failure, is no login."""
    if not exe():
        return False
    try:
        return subprocess.run([exe(), 'login', '--status'], capture_output=True, timeout=timeout).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


@dataclass
class Result:
    ok: bool = False
    status: str = ''
    response: str = ''
    conversation: str = ''
    usage: dict = field(default_factory=dict)
    events: int = 0
    exit: int | None = None


def read_stream(lines) -> Result:
    """The NDJSON `agy` prints: an `init`, `step_update`s, and a last object holding `status` and `response`
    (the `--output-format json` shape). Lines that are not JSON are skipped."""
    r = Result()
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        r.events += 1
        r.conversation = str(ev.get('conversation_id') or r.conversation)
        if 'status' in ev or 'response' in ev:
            r.status = str(ev.get('status') or r.status)
            r.response = str(ev.get('response') or r.response)
            if isinstance(ev.get('usage'), dict):
                r.usage = ev['usage']
    r.ok = r.status.upper() == 'SUCCESS'
    return r


def run_session(prompt: str, worktree: Path, model: str = '', log: Path | None = None,
                timeout: float | None = None, effort: str = '') -> Result:
    """Run one session in `worktree` and read its result; the raw stream goes to `log` when given.
    F919: `effort` (none|low|medium|high|xhigh|max) is passed on as `--effort`."""
    p = subprocess.run(command(prompt, model, effort), cwd=worktree, capture_output=True, text=True, timeout=timeout)
    if log:
        log.write_text(p.stdout + p.stderr, encoding='utf-8')
    r = read_stream(p.stdout.splitlines())
    r.exit = p.returncode
    r.ok = r.ok and p.returncode == 0
    return r


TOKEN_KEYS = ('input_tokens', 'output_tokens', 'thinking_tokens', 'cache_read_tokens', 'total_tokens')


def tokens(r: Result | dict) -> dict:
    """F919: the session's token counts from the stream's `usage` (agy gives tokens, no cost): every
    TOKEN_KEYS entry as an int (0 when missing); total is input+output+thinking when agy leaves it out."""
    u = r.usage if isinstance(r, Result) else (r or {})
    out = {}
    for k in TOKEN_KEYS:
        try:
            out[k] = int(u.get(k) or 0)
        except (TypeError, ValueError):
            out[k] = 0
    if not out['total_tokens']:
        out['total_tokens'] = out['input_tokens'] + out['output_tokens'] + out['thinking_tokens']
    return out


@dataclass
class Limit:
    pool: str
    window: str
    left: int  # percent remaining
    reset: str


def read_usage(text: str) -> list[Limit]:
    """`agy usage`: one tab-separated row per pool and window: pool, window, '77%', reset time."""
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in re.split(r'\t+| {2,}', line.strip()) if c.strip()]
        pct = next((i for i, c in enumerate(cells) if re.fullmatch(r'\d+%', c)), None)
        if pct is None or pct < 1:
            continue
        pool = cells[0] if pct >= 2 else (out[-1].pool if out else '')  # a row with no pool is the last one's
        out.append(Limit(pool, cells[pct - 1], int(cells[pct][:-1]), cells[pct + 1] if pct + 1 < len(cells) else ''))
    return out


def usage(timeout: float = 30) -> list[Limit]:
    if not exe():
        return []
    try:
        p = subprocess.run([exe(), 'usage'], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return []
    return read_usage(p.stdout) if p.returncode == 0 else []


def held_until(limits: list[Limit], pool: str = '') -> datetime | None:
    """The latest reset time of a used-up window (0% left) in `pool` (any when blank); None when none is."""
    out = None
    for lim in limits:
        if lim.left > 0 or (pool and pool.lower() not in lim.pool.lower()):
            continue
        try:
            t = datetime.fromisoformat(lim.reset.replace('Z', '+00:00'))
        except ValueError:
            continue
        out = t if out is None or t > out else out
    return out


def pool_of(model: str) -> str:
    """B1354: the `agy usage` pool a model draws on: 'gemini' for Gemini models, else 'claude' (Claude and GPT)."""
    return 'gemini' if model_id(model or 'opus').lower().startswith('gemini') else 'claude'


def cap(limits: list[Limit] | None = None, model: str = '') -> tuple[float, str] | None:
    """B1354: (reset time as a timestamp, words) when the pool `model` draws on (any pool when blank) has a window
    used up (0% left) whose reset is still ahead; None when it is not capped."""
    limits = usage() if limits is None else limits
    t = held_until(limits, pool_of(model) if model else '')
    if t is None:
        return None
    if t.tzinfo is None:
        t = t.astimezone()
    ts = t.timestamp()
    if ts <= datetime.now().timestamp():
        return None
    pools = sorted({lim.pool for lim in limits if lim.left <= 0 and (not model or pool_of(model) in lim.pool.lower())})
    return ts, f'Antigravity {", ".join(pools) or "usage"} used up till {t.isoformat(timespec="minutes")}'


def note_cap(model: str = '', limits: list[Limit] | None = None) -> float | None:
    """B1354: park antigravity in capped.json till its reset when `agy usage` says its pool is used up, so the
    fallback picks another model meanwhile; the reset time, or None when not capped."""
    got = cap(limits, model)
    if not got:
        return None
    from agent_runner import fallback
    fallback.mark_capped(PROVIDER, got[0])
    return got[0]
