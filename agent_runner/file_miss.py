"""File misses (F637): at landing, the files a task's branch touched that its `files:` did not name, and the
listed files it never touched. A missed file lets two tasks clash; an unused one holds others back.

Each landed task with a `files:` list adds one line to `<notes>/file_misses.jsonl`; `rate_text` sums them up for
`agent-runner cost` and the auto audit's prompt."""
from __future__ import annotations

import json
import re

from agent_runner import plan as P, state as S

FILE = 'file_misses.jsonl'


def _glob_re(pat: str) -> re.Pattern:
    """A `files:` pattern as a regex: `**` any path, `*` within one directory, a bare directory its whole tree."""
    out, i = '', 0
    while i < len(pat):
        if pat.startswith('**', i):
            out, i = out + '.*', i + 2
        elif pat[i] == '*':
            out, i = out + '[^/]*', i + 1
        elif pat[i] == '?':
            out, i = out + '[^/]', i + 1
        else:
            out, i = out + re.escape(pat[i]), i + 1
    return re.compile(out + '(?:/.*)?$')


def meets(pat: str, f: str) -> bool:
    return bool(_glob_re(pat.rstrip('/')).match(f))


def count(listed: list[str], touched: list[str], plan_dir: str = '') -> dict:
    """The misses of one task: `unlisted` touched files no pattern meets (plan files and CHANGELOG.md, which every
    task touches, aside), `unused` listed patterns no touched file meets."""
    skip = lambda f: (plan_dir and f.startswith(plan_dir)) or f in ('CHANGELOG.md', 'GLOSSARY.md')  # noqa: E731
    touched = [f for f in touched if f and not skip(f)]
    return {'listed': len(listed), 'touched': len(touched),
            'unlisted': sorted(f for f in touched if not any(meets(p, f) for p in listed)),
            'unused': sorted(p for p in listed if not any(meets(p, f) for f in touched))}


def record(tid: str, branch: str, base: str) -> dict | None:
    """Count task/<tid>'s misses against `base` (the shared branch before it landed) and add them to the file.
    None, and nothing written, when the task names no files or its branch is gone."""
    try:
        line = next((l for l in S.plan_text(branch) if f'**{tid}**' in l), '')
        listed = P.fields(line).get('files', [])
        if not listed:
            return None
        ref = f'task/{tid}'
        fork = S.git('merge-base', base, ref).stdout.strip()
        if not fork:
            return None
        touched = S.git('diff', '--name-only', '--no-renames', fork, ref).stdout.split('\n')
        got = {'id': tid, **count(listed, touched, pd + '/' if (pd := S.plan_rel('')) not in ('.', '') else '')}
        with S.C.notes(FILE).open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(got) + '\n')
        return got
    except Exception as e:  # a count never stops a landing
        S.note(f'{tid}: file misses not counted: {e}')
        return None


def load() -> list[dict]:
    try:
        text = S.C.notes(FILE).read_text(encoding='utf-8')
    except OSError:
        return []
    rows = []
    for l in text.splitlines():
        try:
            r = json.loads(l)
        except ValueError:
            continue
        if isinstance(r, dict) and isinstance(r.get('unlisted'), list) and isinstance(r.get('unused'), list):
            rows.append(r)
    return rows


def rate_text(rows: list[dict] | None = None) -> str:
    """One line: how many landed tasks touched an unlisted file, and how many named a file they never touched."""
    rows = load() if rows is None else rows
    if not rows:
        return 'File misses: none counted yet.'
    n = len(rows)
    miss = sum(1 for r in rows if r['unlisted'])
    unused = sum(1 for r in rows if r['unused'])
    top = {}
    for r in rows:
        for f in r['unlisted']:
            top[f] = top.get(f, 0) + 1
    often = ', '.join(f'{f} ({c})' for f, c in sorted(top.items(), key=lambda x: -x[1])[:5])
    return (f'File misses: {miss} of {n} landed tasks ({100 * miss // n}%) touched a file their files: did not name; '
            f'{unused} ({100 * unused // n}%) named one they never touched.' + (f' Most missed: {often}.' if often else ''))
