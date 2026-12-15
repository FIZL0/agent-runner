"""F806: a merge parked too often asks the person with every attempt's failure in one 'Why: ...' run of text, its
paths cut where the plan line was shortened. Here that text becomes one short line per attempt (its cause and what
the repair did), a count of the causes ('4 conflicts, 2 test failures'), and each attempt's full paths (from the
ledger, where they are whole) for a details fold."""
from __future__ import annotations

import re

PARKED = re.compile(r'\bfailed its merge \d+ times\b')
WHY = re.compile(r'\s*\bWhy:\s*(.*?)(?=\s+\(asked \d{4}-|\s+—\s|$)', re.S)
ATTEMPT = re.compile(r'(?:^|;\s*)(wip/[A-Za-z]+\d+[a-z0-9]*(?:-\d+)?):\s*')
PATH = re.compile(r'(?<![\w.])/[^\s;,)]*')
GATE_FAILED = r'FAILED or timed out:\s*(\S+)'  # the test gate's line for a failing suite
TAIL = re.compile(r'[;,]?\s*(?:its reason is in|see)\s+/\S*\s*$|[;,]?\s*(?:its reason is in|see)\s*/?\s*$')


def cause_of(text: str) -> tuple[str, str]:
    """(kind, words) of one attempt's gate failure: 'conflict', 'test' (with the test file) or 'other'."""
    if re.search(r'Automatic merge failed|CONFLICT|merge conflict', text):
        return 'conflict', 'merge conflict'
    if m := re.search(GATE_FAILED, text):
        return 'test', f'{m[1].rstrip(".;,")} failed'
    t = re.sub(r'^its gate failed:\s*', '', text).strip(' -;.')
    return 'other', t or 'the gate failed'


def repair_of(text: str) -> str:
    """What the repair session did, short and with no path: 'repaired', or 'no repair: <why>'."""
    m = re.search(r'no repair:\s*(.*)$', text)
    if not m:
        return 'repaired' if re.search(r'repair', text) else ''
    why = TAIL.sub('', m[1]).strip(' ;,.')
    why = PATH.sub('', why).strip(' ;,.')
    return f'no repair: {why}' if why else 'no repair'


def attempts(ask: str, full: dict[str, str] | None = None) -> list[dict]:
    """Each attempt in a parked merge's ask, oldest first: {wip, kind, cause, repair, line, paths}. `full` maps a wip
    branch to its whole reason (the ledger's), whose paths are not cut; [] for an ask that is no parked merge."""
    if not PARKED.search(ask or '') or not (w := WHY.search(ask)):
        return []
    body, out = w[1], []
    hits = list(ATTEMPT.finditer(body))
    for i, m in enumerate(hits):
        text = body[m.end():hits[i + 1].start() if i + 1 < len(hits) else len(body)].strip(' ;')
        whole = (full or {}).get(m[1]) or ''
        kind, cause = cause_of(whole or text)
        repair = repair_of(whole or text)
        paths = [p.rstrip('.') for p in PATH.findall(whole)] if whole else []
        line = f'Attempt {i + 1}: {cause}' + (f'; {repair}' if repair else '')
        out.append({'wip': m[1], 'kind': kind, 'cause': cause, 'repair': repair, 'line': line, 'paths': paths})
    return out


def counted(rows: list[dict]) -> str:
    """The attempts' causes counted, most first: '4 conflicts, 2 test failures'."""
    names = {'conflict': ('conflict', 'conflicts'), 'test': ('test failure', 'test failures'),
             'other': ('other gate failure', 'other gate failures')}
    n = {k: sum(r['kind'] == k for r in rows) for k in names}
    return ', '.join(f'{c} {names[k][c != 1]}' for k, c in sorted(n.items(), key=lambda x: -x[1]) if c)


def without_why(ask: str) -> str:
    """The parked merge's ask without its 'Why: ...' run (the attempts list says it)."""
    return WHY.sub('', ask, count=1) if PARKED.search(ask or '') else ask


def card_line(ask: str) -> str:
    """The card's words for a parked merge: the ask without its Why run, then the causes counted (`counted`)."""
    rows = attempts(ask)
    return f'{without_why(ask).rstrip()} Why: {counted(rows)}.' if rows else ask


def ledger_reasons(tid: str, ledger: str) -> dict[str, str]:
    """wip branch -> the whole reason the ledger gives for `tid`'s parked attempt (the plan's line cuts it)."""
    rx = re.compile(rf'{re.escape(tid)}: not merged, parked as (\S+) — (.*)')
    return {m[1]: m[2].strip() for l in ledger.splitlines() if (m := rx.search(l))}


def gate_reason(output: str) -> str:
    """B1171: a failed gate's reason: the failing suite and its first FAIL line ('tests/test_x.py: FAIL ...'), not the
    output's last line (often an 'ok' line that hides the failure). Falls back to the last line."""
    lines = (output or '').strip().splitlines()
    suites = [m.rstrip('.;,') for m in re.findall(GATE_FAILED, output or '')]
    if not suites:
        return lines[-1].strip()[:200] if lines else ''
    suite, part = suites[0], []
    for l in lines:  # the suite's own section: from its '== suite' line to the next '== '
        if l.startswith('== '):
            part = [] if l[3:].strip() != suite else ['']
        elif part:
            part.append(l)
    fail = next((l.strip() for l in part if re.search(r'\bFAIL', l) and not re.search(GATE_FAILED, l)), '')
    return f'{suite}: {fail}'[:200] if fail else f'{suite} failed'
