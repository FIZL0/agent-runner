"""B1086: a task's report (its finished write-up, markdown) for the outcome card: a short plain summary for the card
and the whole report as HTML (paragraphs, bullets, **bold**, `code`) behind 'Press for details'."""
from __future__ import annotations

import html
import re

SHORT = 200  # the card's summary, in characters at most

_BULLET = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+')


def _inline(s: str) -> str:
    """One line's words as HTML: escaped, then `code`, **bold**, *slanted*."""
    s = html.escape(s, quote=False)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*(.+?)\*\*|__(.+?)__', lambda m: f'<strong>{m[1] or m[2]}</strong>', s)
    return re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)', r'<em>\1</em>', s)


def to_html(text: str) -> str:
    """The report's markdown as HTML: blank lines part paragraphs, '- '/'1. ' lines are list items, '#' lines bold."""
    out: list[str] = []
    para: list[str] = []
    items: list[str] = []
    ordered = False

    def flush():
        nonlocal para, items
        if para:
            out.append('<p>' + ' '.join(_inline(x) for x in para) + '</p>')
            para = []
        if items:
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>' + ''.join(f'<li>{_inline(x)}</li>' for x in items) + f'</{tag}>')
            items = []

    for line in (text or '').splitlines():
        s = line.strip()
        if not s:
            flush()
        elif m := _BULLET.match(line):
            if para:
                flush()
            if not items:
                ordered = m[0].strip()[0].isdigit()
            items.append(s[len(m[0].strip()):].strip())
        elif s.startswith('#'):
            flush()
            out.append('<p><strong>' + _inline(s.lstrip('#').strip()) + '</strong></p>')
        elif items and line[:1].isspace():
            items[-1] += ' ' + s  # a list item's next line
        else:
            if items:
                flush()
            para.append(s)
    flush()
    return ''.join(out)


def plain(text: str) -> str:
    """The report in one line of plain words: no marks of bold, code or bullets."""
    s = ' '.join(_BULLET.sub('', x).lstrip('#').strip() for x in (text or '').splitlines() if x.strip())
    s = re.sub(r'\*\*(.+?)\*\*|__(.+?)__', lambda m: m[1] or m[2], s)
    return ' '.join(s.replace('`', '').split())


def short(text: str, width: int = SHORT) -> str:
    """The card's summary: the report's first paragraph in plain words, cut at a word to `width` with '…'."""
    first = re.split(r'\n\s*\n', (text or '').strip(), maxsplit=1)[0]
    s = plain(first)
    if len(s) <= width:
        return s
    cut = s[:width - 1].rsplit(' ', 1)[0].rstrip(' ,;:')
    return cut + '…'


def needs_details(text: str) -> bool:
    """Whether the whole report says more than its short summary (so the card offers it)."""
    return plain(text) != short(text)
