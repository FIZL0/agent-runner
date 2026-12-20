"""B1181: telling a repair session's real FLAKE:/MAIN: marker line from prose that mentions it."""
from __future__ import annotations

import re


def marker_line(marker: str, line: str) -> str | None:
    """F819/B1181: what follows `marker:` when `line` really is the marker line (only list or bold marks before
    it, names after it), else None: a line that only mentions the marker, as in '- **FLAKE: / MAIN:**: I am
    giving neither', is prose."""
    m = re.match(rf'[\s>*`-]*{marker}:[`*]*:?[`*]*\s*(.*)', line)
    if not m or re.match(r'[/|]|\b(?:FLAKE|MAIN):', m[1]) or re.search(r'`?\b(?:FLAKE|MAIN):', m[1]):
        return None
    return m[1]


def plausible_name(n: str) -> bool:
    """F819: a test name, not a sentence: at most three words outside quotes, and no closing full stop."""
    bare = re.sub(r"""`[^`]*`|"[^"]*"|(?<!\w)'[^']*'(?!\w)""", 'x', n)
    return len(bare.split()) <= 3 and not bare.rstrip().endswith('.')

