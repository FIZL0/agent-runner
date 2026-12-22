"""F784: a bug (B) task proves its fix with evidence, not a claim.

- `--reproduced yes` needs the journal to show a check that failed before the fix (on the main branch, the old code);
- `--reproduced obvious` needs the journal to say why it is an obvious code fix;
- `--reproduced no` needs a by-hand check (`--skipped-check ... --by person|device`) that stays under Needs you until
  the person confirms; with none, the task is not ticked: it blocks with "couldn't reproduce";
- `plan add B "... still broken ..."` links the ticked task it repeats and asks why that task's check missed it.
A repo that keeps no journal is not checked for journal lines.
"""
from __future__ import annotations

import re
from pathlib import Path

_WHERE = re.compile(r'\b(main|before|old code|unfixed|without the fix|pre-?fix)\b', re.I)
_ID = re.compile(r'\b([A-Z]\d+[a-z]?)\b')


def is_bug(tid: str) -> bool:
    return bool(re.match(r'B\d', tid or ''))


def failed_before(journal: str) -> bool:
    """A journal line shows a check failing before the fix: a failure word and where (main, before, the old code)."""
    return any(_WHERE.search(l) and re.search(r'\b(fail\w*|red|errors?|crash\w*|broken|shows? the bug)\b', l, re.I)
               and not re.search(r'\b(did ?n[o\']t|does ?n[o\']t|never|no) (fail|reproduc)', l, re.I)
               for l in (journal or '').splitlines())


def says_obvious(journal: str) -> bool:
    """A why, not the word alone: 'obvious' then ':', 'because' or a dash, then at least three words."""
    return any(not re.search(r'\bnot (so |that )?obvious', l, re.I)
               and re.search(r'\bobvious\w*\s*(:|because\b|since\b|-|—)\s*\S+\s+\S+\s+\S+', l, re.I)
               for l in (journal or '').splitlines())


def refusal(tid: str, reproduced: str | None, by=(), journal: str | None = None, prog: str = 'done',
            blocked: bool = False) -> str | None:
    """Why `done` refuses a bug task's evidence, or None. `journal` the task's journal text (None: no journal kept)."""
    if blocked or not is_bug(tid) or reproduced is None:
        return None
    if reproduced == 'no' and not any(b in ('person', 'device') for b in by or ()):
        return (f"{prog}: {tid} couldn't reproduce the bug and leaves no check by hand, so it is not ticked. Retest "
                f'on the current build (the test device, the Simulator or here) and never ask which build the person '
                f'runs: when it is gone there, tick it with --skipped-check "<what to try and see on your own device>" '
                f'--by device and a journal note naming the build you tried; when unsure, re-queue it with {prog} '
                f'plan add. Nothing ticked.')
    if journal is None:
        return None
    if reproduced == 'yes' and not failed_before(journal):
        return (f'{prog}: {tid} says --reproduced yes but its journal shows no check failing before the fix. Write '
                f'the line in the journal (e.g. "fails on main: <the check> <what it showed>"), then run done again. '
                f'Nothing ticked.')
    if reproduced == 'obvious' and not says_obvious(journal):
        return (f'{prog}: {tid} says --reproduced obvious: write in the journal why it is an obvious code fix '
                f'("obvious: <the wrong line and why>"), then run done again. Nothing ticked.')
    return None


def _ticked(done) -> dict[str, str]:
    try:
        text = Path(done).read_text(encoding='utf-8')
    except (OSError, TypeError):
        return {}
    return {m.group(1): m.group(2) for m in re.finditer(r'^- \[x\] \*\*([A-Z]\d+[a-z]?)\*\*\s*(.*)$', text, re.M)}


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r'[a-z]{4,}', s.lower())} - {'still', 'again', 'broken', 'after', 'fixed', 'when',
                                                                    'with', 'that', 'this', 'does', 'from', 'task'}


def linked(prefix: str, text: str, done) -> str:
    """A bug report that repeats a ticked task ('still', 'again', "didn't fix") names that task and asks why its
    check missed the bug; other text comes back as it is."""
    from agent_runner import outcome
    if prefix != 'B' or not (outcome.still_broken(text) or re.search(r'\bstill\b', text, re.I)) \
            or 'check missed' in text:
        return text
    ticked = _ticked(done)
    old = next((i for i in _ID.findall(text) if i in ticked), None)
    if old is None:
        mine = _words(text)
        best = max(ticked.items(), key=lambda kv: len(mine & _words(kv[1])), default=None)
        if best and len(mine & _words(best[1])) >= 2:
            old = best[0]
    if old is None:
        return text
    m = re.search(r'\bCheck: (.+?)(?: \| |$)', ticked.get(old, ''))
    named = f' ("{m.group(1).strip()}")' if m else ''
    link = f" (still broken after {old}: first say why {old}'s check{named} missed it)"
    from agent_runner.plan import FIELD_START  # B1141: in the description, never glued onto a keyed field
    f = FIELD_START.search(text)
    return f'{text[:f.start()]}{link}{text[f.start():]}' if f else f'{text}{link}'
