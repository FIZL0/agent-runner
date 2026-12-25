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



# --- B1227: a merge gate's failed test files are rerun alone before any repair ----------------------------------
# A failed file prints 'FAILED or timed out: <file>' (the gate's loop); a gate cut off at its cap ends in
# '(gate timed out)', and the file it was in (the last '== <file>' line) is the one rerun.
GATE_FAILURES = (r'(?:^FAILED or timed out: |^== (?=\S+\n(?:(?!== )[^\n]*\n)*\(gate timed out\)\s*\Z))'
                 r'(tests/\S+\.py)')


def retest_cmd(names: list) -> str:
    """The command that reruns failed test files alone, one after another, in the gate's worktree."""
    import shlex
    return ' && '.join(f'timeout 900 python3 {shlex.quote(n)}' for n in names) or 'false'


def record(path, test: str, task: str) -> None:
    """Note a flake (failed in the gate, passed alone) in `path` (.runner/flakes.jsonl): file, task, time."""
    import json
    import time
    from pathlib import Path
    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('a', encoding='utf-8') as f:
            f.write(json.dumps({'test': test, 'task': task, 'time': time.time()}) + '\n')
    except OSError:
        pass
