"""F840a: question rules. Every DECIDE, CONFIRM or BLOCKED an agent files, and every `plan ask`, has a plain-words
headline (no code words, at most HEADLINE_MAX characters) and, for a choice, only the options that are real choices:
none that restates another or only puts it off ('Not now'), and each option of a trade-off carries both its + and its
- line. Technical detail goes in the ask file's "details" field, never in the headline."""
from __future__ import annotations

import json
import re
from pathlib import Path

HEADLINE_MAX = 120
PADDING = ('not now', 'later', 'skip', 'skip it', 'do nothing', 'nothing', 'none', 'none of these', 'other',
           'something else', 'ask me later', 'decide later')
_JARGON = [
    (re.compile(r'`'), 'backticks'),
    (re.compile(r'\b[\w./-]+\.(?:py|js|ts|json|toml|md|css|html|sh|rs|yml|yaml)\b'), 'a file name'),
    (re.compile(r'(?:^|\s)--[a-z][\w-]*'), 'a command flag'),
    (re.compile(r'\b[a-z]+_[a-z_]+\b'), 'a code name with underscores'),
    (re.compile(r'\b[a-z]{2,}[A-Z]\w*\b'), 'a camelCase code name'),
    (re.compile(r'\b\w+\(\)'), 'a function call'),
]

GOOD = ('DECIDE: Should agent-runner keep finished task branches for a week after they land? '
        '[Keep a week (recommended) / Delete at once]')
BAD = 'DECIDE: Prune task/* refs in gitops.prune_branches()? [Yes / No / Not now / Ask me later]'


def headline(why: str) -> str:
    """The headline of a Needs you line: after its label, up to its bracket, link, or first '; ' or '. '."""
    t = re.sub(r'^\s*(?:DECIDE|CONFIRM|BLOCKED):\s*', '', why or '')
    t = re.split(r'\s\[|https?://|;\s|\.\s', t, maxsplit=1)[0]
    return t.strip().rstrip('.').strip()


def headline_problems(text: str) -> list[str]:
    out = []
    if len(text) > HEADLINE_MAX:
        out.append(f'the headline is {len(text)} characters, over {HEADLINE_MAX}: say the project and what is decided '
                   f'in one short sentence, and move the rest to the ask file\'s "details"')
    for rx, what in _JARGON:
        if m := rx.search(text):
            out.append(f'the headline has {what} ({m.group(0).strip()!r}): write it in plain words, and put technical '
                       f'detail in the ask file\'s "details"')
    return out


def _name(o) -> str:
    n = o.get('name', '') if isinstance(o, dict) else str(o)
    return re.sub(r'\s*\(recommended\)\s*$', '', n.strip(), flags=re.I)


def _key(n: str) -> str:
    return ' '.join(re.sub(r'[^\w\s]', ' ', n.casefold()).split())


def _rec(o) -> bool:
    return bool(o.get('rec')) if isinstance(o, dict) else bool(re.search(r'\(recommended\)\s*$', str(o), re.I))


def option_problems(options: list) -> list[str]:
    """What is wrong with a choice's options: none, padding, a repeat, a trade-off with no +/-, recommended not first."""
    if not options:
        return ['the question has no options: end it with them in a bracket, e.g. [Keep it (recommended) / Remove it], '
                'or give "options" in the ask file']
    out, seen = [], {}
    for k, o in enumerate(options):
        n = _name(o)
        key = _key(n)
        if key in PADDING:
            out.append(f'option {n!r} only puts the choice off: leave it out (the person can always answer later)')
        elif key in seen:
            out.append(f'option {n!r} restates option {seen[key]!r}: give each choice once')
        seen.setdefault(key, n)
        if isinstance(o, dict) and (('plus' in o) != ('minus' in o) or o.get('tradeoff') and not ('plus' in o)):
            out.append(f'option {n!r} is a trade-off with no + and - lines: give both "plus" and "minus"')
    if any(_rec(o) for o in options[1:]) and not _rec(options[0]):
        out.append('put the recommended option first')
    if (r := options[0]) and isinstance(r, dict) and _rec(r) and not str(r.get('why', '')).strip() \
            and any('plus' in o or 'minus' in o for o in options if isinstance(o, dict)):
        out.append(f'the recommended option {_name(r)!r} has no "why": say why it is recommended')
    return out


def bracket_options(why: str) -> list[str]:
    m = re.search(r'\[([^\]]*/[^\]]*)\]', why or '')
    return [p.strip() for p in m.group(1).split(' / ') if p.strip()] if m else []


def _ask_options(path: Path | None) -> list:
    try:
        d = json.loads(path.read_text()) if path and path.is_file() else {}
    except (OSError, ValueError):
        return []
    return d.get('options') or [] if isinstance(d, dict) else []


def line_problems(why: str, ask_path: Path | None = None, has_sheet: bool = False) -> list[str]:
    """Problems of a `done --blocked` line: its headline; and a DECIDE's options (bracket, else the ask file's), unless
    a pick sheet or a page (a link) holds the choice."""
    m = re.match(r'\s*(DECIDE|CONFIRM|BLOCKED):', why or '')
    if not m:
        return []
    out = [p for p in headline_problems(headline(why))  # a long one is told in full by its ask file's summary;
           if not (p.startswith('the headline is') and (  # a CONFIRM's or BLOCKED's length is B795's (200)
               m.group(1) != 'DECIDE' or ask_path and ask_path.is_file()))]
    if m.group(1) == 'DECIDE' and not has_sheet:
        opts = bracket_options(why) or _ask_options(ask_path)
        if opts or not re.search(r'https?://|/concept/', why):
            out += option_problems(opts)
    return out


def refusal(prog: str, problems: list[str], what: str = 'Nothing blocked') -> str | None:
    if not problems:
        return None
    return (f'{prog}: the question breaks the question rules:\n' + '\n'.join(f'- {p}' for p in problems) +
            f'\nA good one: {GOOD}\nA bad one: {BAD}\n{what}.')


def yes_no_decide(why: str) -> str:
    """B1282: a CONFIRM or BLOCKED line whose headline is a yes/no question ('Should I use your link?') becomes a
    DECIDE with [Yes / No], so its Needs you card offers answer buttons, not Done/Chat/Drop. Others are kept."""
    m = re.match(r'\s*(CONFIRM|BLOCKED):\s*', why or '')
    if not m:
        return why
    h = headline(why)
    if not (h.rstrip().endswith('?') or re.match(r'(?i)(?:should|shall|can|may|do|does|is|are|will|would)\s+(?:i|we)\b', h)):
        return why
    rest = why[m.end():]
    if bracket_options(rest):
        return 'DECIDE: ' + rest
    q = h.rstrip()
    q = q if q.endswith('?') else q.rstrip('.') + '?'
    tail = rest.strip()[len(h.strip()):] if rest.strip().startswith(h.strip()) else ''
    return f'DECIDE: {q} [Yes / No]{tail}'
