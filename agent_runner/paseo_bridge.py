"""F922: the bridge between agent-runner and the Paseo plugin (paseo-plugin/).

The Paseo plugin's server side runs `python3 -m agent_runner.paseo_bridge needs` and `... answer ROOT ID VALUE`;
this module reads each project's run page (its /snapshot, with the token in <notes>/web.url) and turns its
Needs you items and concepts into decision cards for Paseo's screens, and posts an answer back to /act, so the run
page's own rules (what a button runs, what leaves Needs you) stay the one copy. Standard library only, JSON out.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .ui_model_concept import concept_page

TIMEOUT = 20


def run_page(root: str) -> tuple[str, str]:
    """(base URL, token) of the project's run page from <root>/.runner/web.url; ('', '') when its run is not up."""
    try:
        line = (Path(root) / '.runner' / 'web.url').read_text(encoding='utf-8').split()[0]
    except (OSError, IndexError):
        return '', ''
    u = urlsplit(line)
    return f'{u.scheme}://{u.netloc}{u.path.rstrip("/")}', (parse_qs(u.query).get('t') or [''])[0]


def _call(root: str, path: str, body: dict | None = None) -> dict:
    base, token = run_page(root)
    if not base:
        return {'ok': False, 'out': 'its run is not up'}
    req = urllib.request.Request(f'{base}{path}?t={token}', method='POST' if body is not None else 'GET',
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json', 'X-Token': token})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read() or b'{}')
    except (urllib.error.URLError, OSError, ValueError) as e:
        return {'ok': False, 'out': f'run page did not answer: {e}'}


def _answers(row: dict) -> list[dict]:
    """The answer buttons, recommended first (a DECIDE's), each with its plus/minus line."""
    xs = [{'label': str(a.get('label', '')), 'value': str(a.get('value', '')), 'rec': bool(a.get('rec')),
           'plus': str(a.get('plus') or ''), 'minus': str(a.get('minus') or '')} for a in row.get('answers') or []]
    return sorted(xs, key=lambda a: not a['rec'])


def _concept_options(copy: str) -> list[dict]:
    """A concept's options in full (name, recommended, every paragraph), from its local page copy."""
    try:
        got = concept_page(Path(copy).read_text(encoding='utf-8', errors='replace'))
    except OSError:
        return []
    return [{'name': o['name'], 'rec': bool(o['rec']), 'body': [str(b) for b in o.get('body') or []]}
            for o in got.get('options') or []]


def _link(root: str, url: str, concept: str) -> str:
    """The full page to open beside the card: the run page's own concept copy, or the item's https page."""
    base, token = run_page(root)
    if concept and base:
        return f'{base}/concept/{concept}?t={token}'
    return url if url.startswith('http') else ''


def cards(snap: dict, root: str) -> list[dict]:
    """The snapshot's Needs you items and waiting concepts as Paseo decision cards (one shape for both)."""
    project = Path(root).name
    out = []
    for row in snap.get('needs') or []:
        d = row.get('detail') or {}
        out.append({'project': project, 'root': root, 'id': row.get('id', ''), 'kind': row.get('label', ''),
                    'topic': row.get('title', ''), 'question': d.get('question') or row.get('ask_short') or row.get('what', ''),
                    'age': row.get('age', ''), 'steps': list(d.get('steps') or []), 'notes': list(d.get('notes') or []),
                    'answers': _answers(row), 'options': [], 'link': _link(root, row.get('url', ''), row.get('concept', ''))})
    by_id = {c['id']: c for c in out}
    for c in snap.get('concepts') or []:
        if c.get('history'):  # a concept already answered: its page stays on the run page's list, not a card
            continue
        opts = _concept_options(c.get('copy') or '')
        if c.get('id') in by_id:  # waiting on Needs you too: its card gets the options in full
            by_id[c['id']]['options'] = sorted(opts, key=lambda o: not o['rec'])
            continue
        out.append({'project': project, 'root': root, 'id': c.get('id', ''), 'kind': 'CONCEPT',
                    'topic': c.get('title', ''), 'question': 'Pick an option to build', 'age': '',
                    'steps': [], 'notes': [], 'options': sorted(opts, key=lambda o: not o['rec']),
                    'answers': [{'label': o['name'], 'value': o['name'], 'rec': o['rec'], 'plus': '', 'minus': ''}
                                for o in sorted(opts, key=lambda o: not o['rec'])],
                    'link': _link(root, c.get('url', ''), c.get('concept') or c.get('id', ''))})
    return out


def projects() -> list[str]:
    """The projects Runner Home knows that have a run page address."""
    from .home import load_registry
    return [p for p in load_registry()['projects'] if (Path(p) / '.runner' / 'web.url').is_file()]


def needs(roots: list[str] | None = None) -> dict:
    """Every project's cards, and the projects whose run page did not answer."""
    got, down = [], []
    for root in roots if roots is not None else projects():
        snap = _call(root, '/snapshot')
        if 'needs' not in snap:
            down.append({'project': Path(root).name, 'root': root, 'why': snap.get('out', 'no snapshot')})
            continue
        got += cards(snap, root)
    return {'ok': True, 'cards': got, 'down': down}


def answer(root: str, tid: str, value: str, typed: bool = False) -> dict:
    """An answer button pressed in Paseo, or words typed (`typed`): the run page's own `answer` action."""
    r = _call(root, '/act', {'name': 'answer', 'args': {'tid': tid, 'text': value, 'button': not typed}})
    return {'ok': bool(r.get('ok')), 'out': str(r.get('said') or r.get('out') or '')}


def main(argv: list[str]) -> int:
    if argv[:1] == ['needs']:
        print(json.dumps(needs(argv[1:] or None), ensure_ascii=False))
        return 0
    typed = '--typed' in argv
    argv = [a for a in argv if a != '--typed']
    if argv[:1] == ['answer'] and len(argv) == 4:
        r = answer(*argv[1:], typed=typed)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r['ok'] else 1
    print('usage: python3 -m agent_runner.paseo_bridge needs [ROOT...] | answer ROOT ID VALUE [--typed]', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
