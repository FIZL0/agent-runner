"""F597: the until check `reply:OWNER/REPO#N`: a blocked task waits on an outside event, a reply on a GitHub issue or
pull request (any repo), read with `gh` by the until watch's rounds (until_watch).

It passes once, after the wait began (its first round), the issue or pull request gets a comment or a review by someone
other than us (the login `gh` is on), or the pull request is merged. An older comment, or one of our own, never passes
it. What the reply said is kept (`said_of`), so the reopened task carries it as a note, and the reopen is pushed to the
home screen app.
"""
from __future__ import annotations

import json
import os
import re
import subprocess as sp
import time

from agent_runner import state as S

REF = re.compile(r'([A-Za-z0-9][A-Za-z0-9_.-]*)/([A-Za-z0-9_.-]+)#([0-9]+)')
FILE = 'until-reply.json'   # {check: {'since': ISO time the wait began, 'reply': what passed it}}
GH_TIMEOUT = 20.0
_ME: list[str] = []


def gh(args: list[str]) -> tuple[int, str]:
    """Run `gh args`: (exit code, stdout). Tests replace it."""
    try:
        r = sp.run(['gh', *args], capture_output=True, text=True, timeout=GH_TIMEOUT, stdin=sp.DEVNULL)
    except (OSError, sp.SubprocessError) as e:
        return 127, str(e)
    return r.returncode, r.stdout if not r.returncode else (r.stderr.strip() or r.stdout)


def me() -> str:
    """The login `gh` is on: our own comments never pass a wait. '' when it cannot be told."""
    if not _ME:
        rc, out = gh(['api', 'user', '--jq', '.login'])
        if rc:
            return ''
        _ME.append(out.strip())
    return _ME[0]


def now_iso(now: float | None = None) -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() if now is None else now))


def _path(c):
    return (c or S.C).notes(FILE)


def _read(c) -> dict:
    try:
        d = json.loads(_path(c).read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return {}
    return d if isinstance(d, dict) else {}


def _write(c, d: dict) -> None:
    p = _path(c)
    tmp = p.with_suffix('.json-tmp')
    try:
        tmp.write_text(json.dumps(d, indent=1), encoding='utf-8')
        os.replace(tmp, p)
    except OSError as e:
        S.log(f'could not note the reply waits ({e})')


def label(value: str) -> str:
    return f'a reply on {value}'


def _events(owner: str, repo: str, n: str) -> tuple[list[dict] | None, str]:
    """([{'who', 'at', 'text'}] of the issue's comments, a pull request's reviews and its merge), or (None, why)."""
    base = f'repos/{owner}/{repo}'
    rc, out = gh(['api', f'{base}/issues/{n}'])
    if rc:
        return None, f'gh cannot read {owner}/{repo}#{n}: {" ".join(out.split())[:120]}'
    try:
        issue = json.loads(out)
        rc, out = gh(['api', '--paginate', f'{base}/issues/{n}/comments?per_page=100'])
        if rc:
            return None, f'gh cannot read its comments: {" ".join(out.split())[:120]}'
        got = [{'who': (x.get('user') or {}).get('login') or '', 'at': x.get('created_at') or '',
                'text': x.get('body') or ''} for x in _list(out)]
        pr = issue.get('pull_request')
        if pr:
            rc, out = gh(['api', '--paginate', f'{base}/pulls/{n}/reviews?per_page=100'])
            if not rc:
                got += [{'who': (x.get('user') or {}).get('login') or '', 'at': x.get('submitted_at') or '',
                         'text': x.get('body') or f'review: {str(x.get("state") or "").lower()}'} for x in _list(out)]
            if pr.get('merged_at'):
                got.append({'who': '', 'at': pr['merged_at'], 'text': 'the pull request was merged'})
    except (ValueError, AttributeError, TypeError) as e:
        return None, f'gh said what cannot be read ({e})'
    return got, ''


def _list(out: str) -> list[dict]:
    """`gh api --paginate` joins pages as `[...][...]`: every page's items."""
    out, items, dec, i = out.strip(), [], json.JSONDecoder(), 0
    while i < len(out):
        page, i = dec.raw_decode(out, i)
        items += [x for x in page if isinstance(x, dict)] if isinstance(page, list) else []
        while i < len(out) and out[i].isspace():
            i += 1
    return items


def run(value: str, c=None, now: float | None = None) -> tuple[str, str]:
    """The check `reply:value` once: (PASSED, NOT_YET or CANNOT, words)."""
    from agent_runner import until
    m = REF.fullmatch(value)
    if not m:
        return until.CANNOT, f'{value!r} is no OWNER/REPO#N'
    check = f'reply:{value}'
    d = _read(c)
    r = d.get(check) or {}
    if r.get('reply'):
        return until.PASSED, r['reply']
    if not r.get('since'):  # the wait begins: only what comes after it counts (two rounds back, for a reply that
        from agent_runner.until_watch import EVERY  # came between the block and the first round)
        d[check] = r = {'since': now_iso((time.time() if now is None else now) - 2 * EVERY)}
        _write(c, d)
    got, why = _events(*m.groups())
    if got is None:
        return until.CANNOT, why
    mine = me()
    if not mine:
        return until.CANNOT, 'gh cannot tell which login is ours (gh auth status)'
    new = sorted((e for e in got if e['at'] > r['since'] and e['who'] != mine), key=lambda e: e['at'])
    if not new:
        return until.NOT_YET, f'no reply since {r["since"][:16].replace("T", " ")}'
    e = new[0]
    reply = ' '.join(f'{e["who"] + ": " if e["who"] else ""}{e["text"]}'.split())[:400]
    d = _read(c)
    d[check] = {**r, 'reply': reply}
    _write(c, d)
    return until.PASSED, reply


def said_of(checks: list[str], c=None) -> str:
    """'reply on o/r#4 — alice: thanks, fixed' for the reply checks among `checks` that passed; ''."""
    d = _read(c)
    return '; '.join(f'{label(x[6:])}: {d[x]["reply"]}' for x in checks
                     if x.startswith('reply:') and (d.get(x) or {}).get('reply'))


def forget(checks: list[str], c=None) -> None:
    """Drop the kept state of `checks` once their task reopened: a new wait on the same issue starts afresh."""
    d = _read(c)
    if any(x in d for x in checks):
        _write(c, {k: v for k, v in d.items() if k not in checks})


def push(line: str, c=None) -> None:
    """Push `line` to the home screen app; nothing when no device has notifications on."""
    try:
        from agent_runner import web_push
        web_push.notify(line, [(c or S.C).notes(web_push.FILE)])
    except Exception as e:  # noqa: BLE001 - a push never stops a reopen
        S.log(f'could not push the reply ({e})')
