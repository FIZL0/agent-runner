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


# --- F853: a test file that flakes again and again gets a T task to make it deterministic -----------------------
REPEAT = 3
REPEAT_WINDOW = 7 * 86400


def _read(path) -> list:
    import json
    from pathlib import Path
    out = []
    try:
        lines = Path(path).read_text(encoding='utf-8').splitlines()
    except OSError:
        return out
    for ln in lines:
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get('test'):
            out.append(e)
    return out


def repeat_flakes(path, now: float | None = None) -> dict:
    """Test files with at least REPEAT flakes in the last REPEAT_WINDOW seconds: {file: [their records]}."""
    import time
    now = time.time() if now is None else now
    by: dict = {}
    for e in _read(path):
        if now - float(e.get('time') or 0) <= REPEAT_WINDOW:
            by.setdefault(e['test'], []).append(e)
    return {t: es for t, es in by.items() if len(es) >= REPEAT}


def fix_text(test: str, es: list) -> str:
    """The T task's text: the file, its flakes (task, day) and the output of the failing checks when kept."""
    import time
    seen = '; '.join(f"{e.get('task', '?')} {time.strftime('%Y-%m-%d', time.localtime(float(e.get('time') or 0)))}"
                     for e in es)
    outs = ' | '.join(str(e['output']).strip()[-300:] for e in es if e.get('output'))
    return (f'{test} flaked {len(es)} times in 7 days (failed in a merge gate, passed alone: {seen}). '
            f'Make it deterministic: find what the failing checks race and wait on that, not a longer timeout.'
            + (f' Failing output: {outs}' if outs else ' Failing output: see those tasks\' gate logs.')
            + f' Check: `for i in 1 2 3 4 5; do python3 {test} || exit 1; done` passes beside a busy machine.')


def queue_fixes(path, add, is_open, log=print, now: float | None = None) -> list:
    """F853: add one T task per repeatedly flaking file, none while the one added before is still open.
    `add(test, text)` files it and returns its id (None: not filed); `is_open(id)` says if a task is open.
    The ids are kept in flake_tasks.json beside `path`. Returns the ids added."""
    import json
    from pathlib import Path
    state = Path(path).with_name('flake_tasks.json')
    try:
        known = json.loads(state.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        known = {}
    added = []
    for test, es in sorted(repeat_flakes(path, now).items()):
        if known.get(test) and is_open(known[test]):
            continue
        tid = add(test, fix_text(test, es))
        if not tid:
            continue
        known[test] = tid
        added.append(tid)
        log(f'{test} flaked {len(es)} times in 7 days; {tid} queued to make it deterministic')
    if added:
        try:
            state.write_text(json.dumps(known), encoding='utf-8')
        except OSError:
            pass
    return added


def plan_hooks(repo):
    """The real `add` and `is_open` for queue_fixes: `run plan add T … --pri normal` and `run plan <ID>`."""
    import re as _re
    import subprocess
    from pathlib import Path
    runner = [str(Path(__file__).resolve().parent.parent / 'run')]

    def add(test, text):
        r = subprocess.run([*runner, 'plan', 'add', 'T', text, '--files', test, '--pri', 'normal'], cwd=repo,
                           capture_output=True, text=True)
        m = _re.search(r'\b(T\d+[a-z]?)\b', r.stdout) if r.returncode == 0 else None
        return m[1] if m else None

    def is_open(tid):
        r = subprocess.run([*runner, 'plan', tid], cwd=repo, capture_output=True, text=True)
        return r.returncode != 0 or '- [ ]' in r.stdout

    return add, is_open
