"""F640 (concept K37): Watchers: something that checks on a schedule and acts. One kind, three modes:

    check   check only: the free check runs every `every` minutes; when it passes, `then` is done directly, no model
    agent   check then agent (the default): when the free check passes, one agent session (a queued task) reads what
            changed and acts; `cap` counts those sessions per day
    timer   agent on timer: an agent session (a queued task) every `every` minutes with the watcher's words, for what no
            check can read; the cap is required

A watcher: {id: W<n>, text, mode, check (an until check, `kind:value`, or `url:URL`: the page changed since the
first read), every (minutes), then ('notify' or 'task'), keep (go on after it fired, else done), cap (agent sessions a
day), state (open, paused, done), last: {at, result, words}, runs: {day: n}, task}. Kept in the run's notes folder as
watchers.json, like goals. `tick` is the loop's pass; `main` is `run watch …`, what a chat files a watcher with.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

FILE = 'watchers.json'
MODES = ('check', 'agent', 'timer')
MODE_WORDS = {'check': 'check only', 'agent': 'check then agent', 'timer': 'agent on timer'}
THENS = ('notify', 'task')
EVERY = 10  # minutes between checks, by default
CAP = 3  # agent sessions a day, by default
PAUSED, OPEN, DONE = 'paused', 'open', 'done'
CAP_REACHED = 'cap reached'


def path(runner_dir: Path) -> Path:
    return Path(runner_dir) / FILE


def load(runner_dir: Path) -> list[dict]:
    try:
        d = json.loads(path(runner_dir).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [w for w in d if isinstance(w, dict) and w.get('id')] if isinstance(d, list) else []


def save(runner_dir: Path, ws: list[dict]) -> None:
    p = path(runner_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(ws, indent=1), encoding='utf-8')
    tmp.replace(p)


def problem(mode: str, check: str, then: str, every: float, cap: int) -> str:
    """Why these settings make no watcher, or ''."""
    if mode not in MODES:
        return f'mode is one of {", ".join(MODES)}'
    if mode != 'timer' and not check:
        return 'say what to check (--check), or use mode timer'
    if then.startswith('step:'):
        why = _step_problem(then[5:])
        if why:
            return why
    elif then not in THENS:
        return f'then is one of {", ".join(THENS)}, or step:NAME'
    if every <= 0:
        return 'every is minutes, above 0'
    if mode != 'check' and cap <= 0:
        return 'an agent watcher needs a cap above 0'
    if check.startswith('ci:') and not check[3:].strip():
        return 'ci: names a branch, as ci:main'
    if check and not check.startswith(('url:', 'ci:')):
        try:
            from agent_runner import until
            why = until.problem(check)
        except Exception:  # noqa: BLE001 - no config loaded: taken as written
            why = ''
        if why:
            return why
    return ''


def _step_problem(name: str) -> str:
    """F641: why `then: step:NAME` names no step ([run.checks.NAME] in runner.toml), or ''."""
    if not name:
        return 'step: names a check, as step:NAME'
    try:
        from agent_runner import state as S
        from agent_runner import until
        if S.C is None:
            return ''
        names = until.checks()
    except Exception:  # noqa: BLE001 - no config loaded: taken as written
        return ''
    return '' if name in names else f'no check {name!r} in [run.checks] of runner.toml'


def add(runner_dir: Path, text: str, *, mode: str = 'agent', check: str = '', then: str = 'notify',
        every: float = EVERY, keep: bool = False, cap: int = CAP) -> dict:
    """A new open watcher; ValueError when its settings make none."""
    text = (text or '').strip()
    if not text:
        raise ValueError('say what the watcher is for')
    why = problem(mode, check, then, every, cap)
    if why:
        raise ValueError(why)
    ws = load(runner_dir)
    n = max([int(w['id'][1:]) for w in ws if w['id'][1:].isdigit()] or [0]) + 1
    w = {'id': f'W{n}', 'text': text, 'mode': mode, 'check': check, 'every': every, 'then': then, 'keep': keep,
         'cap': cap, 'state': OPEN, 'last': None, 'runs': {}, 'task': None}
    save(runner_dir, ws + [w])
    return w


def mark(runner_dir: Path, wid: str, **changes) -> dict | None:
    ws = load(runner_dir)
    for w in ws:
        if w['id'] == wid:
            w.update(changes)
            save(runner_dir, ws)
            return w
    return None


def pause(runner_dir: Path, wid: str) -> dict | None:
    return mark(runner_dir, wid, state=PAUSED)


def resume(runner_dir: Path, wid: str) -> dict | None:
    return mark(runner_dir, wid, state=OPEN, why='')


def remove(runner_dir: Path, wid: str) -> bool:
    ws = load(runner_dir)
    left = [w for w in ws if w['id'] != wid]
    if len(left) == len(ws):
        return False
    save(runner_dir, left)
    return True


def listed(runner_dir: Path) -> list[dict]:
    """Every watcher not done: what the Goals tab lists."""
    return [w for w in load(runner_dir) if w.get('state') != DONE]


def describe(w: dict) -> str:
    """One line: its mode, what it checks, how often, and what it does."""
    what = w.get('check') or 'its words'
    do = {'notify': 'notify', 'task': 'queue a task'}.get(w.get('then'), '') if w.get('mode') == 'check' else 'an agent acts'
    if w.get('mode') == 'check' and str(w.get('then') or '').startswith('step:'):
        do = f'run step {w["then"][5:]}'
    return f'{MODE_WORDS.get(w.get("mode"), "")} · {what} · every {w.get("every")} min · {do}'


# --- the checks ---------------------------------------------------------------------------------------------------

def read_url(url: str) -> str:
    with urllib.request.urlopen(url, timeout=10) as r:  # noqa: S310 - a URL the person or their chat gave
        return hashlib.sha256(r.read()).hexdigest()


def read_ci(branch: str) -> str:
    """F641: the conclusion of the latest finished CI run on `branch` (gh run list): 'success', 'failure', … or ''."""
    import subprocess as sp
    p = sp.run(['gh', 'run', 'list', '--branch', branch, '--status', 'completed', '--limit', '1', '--json', 'conclusion'],
               capture_output=True, text=True, timeout=30, check=False)
    if p.returncode != 0:
        raise OSError((p.stderr or p.stdout).strip()[:120] or f'gh exited {p.returncode}')
    runs = json.loads(p.stdout or '[]')
    return (runs[0].get('conclusion') or '') if runs else ''


def ci_words(conclusion: str) -> str:
    return 'went green' if conclusion == 'success' else f'went red ({conclusion})'


def run_check(w: dict, until_run=None, url_read=read_url, ci_read=read_ci) -> tuple[str, str, dict]:
    """(passed, not yet or cannot run, words, changes to keep) for `w`'s check, once, now."""
    from agent_runner import until
    check = (w.get('check') or '').strip()
    if check.startswith('ci:'):  # F641: the latest CI run's conclusion changed since the last read
        check = 'ci:' + check[3:].strip()
        try:
            got = ci_read(check[3:])
        except Exception as e:  # noqa: BLE001 - no gh, no login: a check that cannot run, never a stop
            return until.CANNOT, f'could not read CI on {check[3:]}: {e}', {}
        seen = w.get('seen')
        if not got or got == seen:
            return until.NOT_YET, 'no new result' if seen is not None else 'no CI run yet', {}
        if seen is None:
            return until.NOT_YET, f'first read kept: {got}', {'seen': got}
        return until.PASSED, f'CI on {check[3:]} {ci_words(got)}', {'seen': got}
    if check.startswith('url:'):
        try:
            got = url_read(check[4:])
        except Exception as e:  # noqa: BLE001 - a page gone is a check that cannot run, never a stop
            return until.CANNOT, f'could not read {check[4:]}: {e}', {}
        seen = w.get('seen')
        if seen is None:
            return until.NOT_YET, 'first read kept', {'seen': got}
        return (until.PASSED, 'the page changed', {'seen': got}) if got != seen else (until.NOT_YET, 'unchanged', {})
    r, words = (until_run or until.run)(check)
    return r, words, {}


def _day(now: float) -> str:
    return dt.date.fromtimestamp(now).isoformat()


def agent_text(w: dict, words: str) -> str:
    if w.get('mode') == 'timer':
        return f'Watcher {w["id"]}: {w["text"]}. Look now, act on what needs it (queue tasks, notify), and say what you saw'
    return (f'Watcher {w["id"]}: its check {w["check"]} fired ({words}). {w["text"]}. Read what changed and act on it '
            f'(queue tasks, notify)')


def due(w: dict, now: float) -> bool:
    last = (w.get('last') or {}).get('at') or 0
    return w.get('state') == OPEN and now - last >= float(w.get('every') or EVERY) * 60


def tick(runner_dir: Path, *, now: float | None = None, until_run=None, url_read=read_url, queue=None, notify=None,
         open_ids=None, log=print, ci_read=read_ci, step_run=None) -> list[str]:
    """The loop's pass over open watchers that are due: check, then act. What it did, one line each.
    queue(kind, text) files a task and answers its id; notify(line) tells the person; open_ids() the open task ids."""
    from agent_runner import until
    now = time.time() if now is None else now
    said = []
    for w in load(runner_dir):
        if w.get('state') == PAUSED and w.get('why') == CAP_REACHED and w.get('capday') != _day(now):
            w = mark(runner_dir, w['id'], state=OPEN, why='') or w  # a new day: the cap starts again
        if not due(w, now):
            continue
        wid = w['id']
        if w['mode'] == 'timer':
            r, words, keep = until.PASSED, 'its time', {}
        else:
            r, words, keep = run_check(w, until_run, url_read, ci_read)
        changes = {'last': {'at': now, 'result': r, 'words': words}, **keep}
        if r == until.PASSED:
            changes.update(_act(w, words, now, queue, notify, open_ids, step_run))
            said.append(f'watcher {wid}: {words}: {changes.get("did", "")}')
        mark(runner_dir, wid, **changes)
    for line in said:
        log(line)
    return said


def _act(w: dict, words: str, now: float, queue, notify, open_ids, step_run=None) -> dict:
    wid, ch = w['id'], {}
    if w['mode'] == 'check':
        line = f'Watcher {wid}: {w["text"]} ({words})'
        then = str(w.get('then') or '')
        if then.startswith('step:'):  # F641: run a step: the named check's command, its result told
            from agent_runner import until
            r, said = (step_run or until.run)(f'check:{then[5:]}')
            ok = 'done' if r == until.PASSED else 'failed'
            notify(f'{line}: step {then[5:]} {ok}' + (f' ({said})' if said else ''))
            ch['did'] = f'ran step {then[5:]}: {ok}'
        elif then == 'task':
            tid = queue('F', f'{line}. Do what the watcher says')
            ch['did'] = f'queued {tid}'
        else:
            notify(line)
            ch['did'] = 'notified'
    else:
        if w.get('task') and open_ids and w['task'] in open_ids():
            return {'did': f'{w["task"]} still open'}  # one agent session at a time
        day = _day(now)
        runs = dict(w.get('runs') or {})
        if runs.get(day, 0) >= int(w.get('cap') or CAP):
            return {'state': PAUSED, 'why': CAP_REACHED, 'capday': day, 'did': CAP_REACHED}
        tid = queue('R', agent_text(w, words))
        runs = {day: runs.get(day, 0) + 1}
        ch.update(runs=runs, task=tid, did=f'queued {tid}')
    if not w.get('keep') and w['mode'] != 'timer':
        ch['state'] = DONE
    return ch


def loop_tick(c, log) -> None:
    """The run loop's call, once a tick: tasks filed with plan add, a push to the person's devices and a log line."""
    from agent_runner import plan as P

    def queue(kind, text):
        tid = P.add(kind, text, todo=c.todo, done=c.done)
        msg = f'add {tid} (watcher)'  # B1033: committed as `plan add` does, so no merge waits on the edit
        try:
            if getattr(c, 'plan_external', False):
                from agent_runner import plansync
                if out := plansync.publish(c, msg):
                    log(out)
            else:
                P._commit(Path(c.root), [Path(c.todo), Path(c.done)], msg)
        except Exception as e:  # noqa: BLE001 - a commit failure never stops the loop
            log(f'watcher task {tid} not committed ({e})')
        return tid

    def notify(line):
        log(line)
        try:
            from agent_runner import web_push
            web_push.notify(line, [c.notes(web_push.FILE)])
        except Exception as e:  # noqa: BLE001 - a push never stops the loop
            log(f'could not push ({e})')

    def open_ids():
        return {t.rstrip('.') for _, box, t, _, _ in P.iter_tasks(P.lines(c.todo)) if box != 'x'}

    tick(Path(c.notes()), queue=queue, notify=notify, open_ids=open_ids, log=log)


# --- run watch … ---------------------------------------------------------------------------------------------------

USAGE = """\
run watch add "<what for>" [--check KIND:VALUE] [--mode check|agent|timer] [--then notify|task] [--every MIN]
                           [--keep] [--cap N]
run watch list | pause W1 | resume W1 | rm W1
Checks: version:X.Y.Z, login:P, tool:NAME, check:NAME, date:YYYY-MM-DD, reply:OWNER/REPO#N, url:URL (the page changed),
ci:BRANCH (the latest CI run on BRANCH went red or green). --then step:NAME runs [run.checks.NAME]'s command.
Modes: check (no model: notify or queue a task), agent (default: an agent acts when the check passes),
timer (an agent looks every MIN minutes; --cap agent sessions a day)."""


def main(argv: list[str]) -> int:
    from agent_runner import state as S
    if S.C is None:
        S.init()
    d = Path(S.C.notes())
    if not argv or argv[0] in ('-h', '--help'):
        print(USAGE)
        return 0 if argv else 2
    cmd, rest = argv[0], argv[1:]
    if cmd == 'list':
        for w in listed(d):
            print(f'{w["id"]} {w["state"]}{" (" + w["why"] + ")" if w.get("why") else ""}: {w["text"]} · {describe(w)}')
        return 0
    if cmd in ('pause', 'resume', 'rm') and rest:
        ok = {'pause': pause, 'resume': resume, 'rm': remove}[cmd](d, rest[0])
        print(f'{cmd} {rest[0]}' if ok else f'no watcher {rest[0]}')
        return 0 if ok else 1
    if cmd == 'add':
        opts = {'mode': 'agent', 'check': '', 'then': 'notify', 'every': EVERY, 'keep': False, 'cap': CAP}
        words, i = [], 0
        while i < len(rest):
            a = rest[i]
            if a == '--keep':
                opts['keep'] = True
            elif a.startswith('--') and a[2:] in opts and i + 1 < len(rest):
                v = rest[i + 1]
                i += 1
                try:
                    opts[a[2:]] = float(v) if a == '--every' else int(v) if a == '--cap' else v
                except ValueError:
                    print(f'{a} takes a number', file=sys.stderr)
                    return 2
            else:
                words.append(a)
            i += 1
        try:
            w = add(d, ' '.join(words), **opts)
        except ValueError as e:
            print(f'no watcher: {e}', file=sys.stderr)
            return 2
        print(f'added watcher {w["id"]}: {describe(w)}')
        return 0
    print(USAGE, file=sys.stderr)
    return 2
