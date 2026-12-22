"""C71: reading the DECIDE question out of a message, taken out of plan.py with no change.

`plan` still reaches every name here (`plan.decide_question`) through its module list."""
from __future__ import annotations

import re


DECIDE_LINE = re.compile(r'^[\s>*_`]*DECIDE:[\s*_`]*(.+?)[\s*_`]*$')  # F135: a line `DECIDE: <the question>`


def decide_question(text: str) -> str:
    """F135: the question work waits on in Claude's last message `text`, '' for none: its last non-empty line
    `DECIDE: <the question>` (only the last, so a status quoting another item's DECIDE line is none). B840: it is whole
    up to QUESTION_MAX, and `on_a_line`."""
    q = ' '.join(m[1].split()) if text.strip() and (m := DECIDE_LINE.match(text.strip().splitlines()[-1])) else ''
    if not q and text.strip():
        q = _wrapped_decide(text.strip().splitlines())
    return cut_question(on_a_line(q), QUESTION_MAX)


def _wrapped_decide(lines: list) -> str:
    """B871: a DECIDE line wrapped over several lines at the end of the last paragraph: the lines from the nearest
    `DECIDE:` line down, joined. Only when that line leaves its bracket of options open (so the lines below carry it
    on); a status that quotes a whole DECIDE and then says more is none."""
    for i in range(len(lines) - 2, -1, -1):
        if not lines[i].strip():
            return ''
        if m := DECIDE_LINE.match(lines[i]):
            head = m[1]
            if head.count('[') <= head.count(']'):
                return ''
            return ' '.join(' '.join([head] + lines[i + 1:]).split())
    return ''


QUESTION_MAX = 2000  # B840: a guard only; a view with little room cuts the question itself


def on_a_line(q: str) -> str:
    """B840: question `q` without the two marks that end or begin a block on a task line (`asks`, `_block_at`), so its
    item under Needs you keeps all of it. As long as before."""
    return q.replace(' — ', ' – ').replace(' BLOCKED: ', ' BLOCKED; ')


def cut_question(q: str, most: int = 240) -> str:
    """Question `q` in `most` characters. F181d: a long one is cut before the bracket of options (and any links) that
    ends it, which is kept for its buttons. 240: as questions were filed before B840, to know one by those words."""
    if len(q) <= most:
        return q
    end = m[0] if (m := re.search(r' \[[^\[\]]+ / [^\[\]]+\]\.?(?: https?://\S+)*$', q)) else ''
    head, room = q[:len(q) - len(end)], max(most - 1 - len(end), 100)  # a long bracket still leaves the question 100
    return q if len(head) <= room else head[:room].rsplit(' ', 1)[0] + '…' + end


OPTIONS_END = re.compile(r'\s*\[([^\[\]]+ / [^\[\]]+)\]\.?((?: https?://\S+)*)$')  # F830a: the bracket of options


def question_options(q: str) -> tuple[str, list[dict], str]:
    """F830a: question `q` split into (its words, its options as {'name', 'rec'}, the links after the bracket). An
    option marked '(recommended)' has rec True, its name without the mark. No bracket: (q, [], '')."""
    m = OPTIONS_END.search(q)
    if not m:
        return q, [], ''
    opts = []
    for o in m[1].split(' / '):
        rec = bool(re.search(r'\(recommended\)', o, re.I))
        opts.append({'name': ' '.join(re.sub(r'\(recommended\)', '', o, flags=re.I).split()), 'rec': rec})
    return q[:m.start()].rstrip(), opts, m[2].strip()


def with_options(words: str, opts: list[dict], links: str = '') -> str:
    """F830a: a question back from `question_options`' parts; the recommended option keeps its mark."""
    if not opts:
        return ' '.join(x for x in (words, links) if x)
    names = ' / '.join(o['name'] + (' (recommended)' if o.get('rec') else '') for o in opts)
    return ' '.join(x for x in (f'{words} [{names}]', links) if x)
