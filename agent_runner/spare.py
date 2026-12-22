"""Spare limit (F823a, `[run] spare_limit`, off by default): near the weekly usage reset, an idle run queues one research
task tagged `(spare)`, so Claude usage that would expire finds useful work. Modelled on audit.py (on, idle, tick, queue).

It queues only when every rule in `verdict` holds: the 7-day window resets within WINDOW, weekly use is under
`weekly_max`, session use under SESSION_CAP (or `session_max` when lower), the usage reading is known and fresh, no other
fewer (spare) tasks are open or running for this Claude login on this machine in any project (`claims`) than
`pace` allows (F829b: 1 to MAX_OPEN, from the unused weekly % per hour left), and fewer than
PROPOSALS (spare) proposals of this project wait for an answer. A run queues one only on an idle slot with nothing it may start (`room`). Usage is read again before each queue, since other
machines may share the login. A (spare) session that reaches a limit is held and resumed as cap_hold does for any task,
never counted as a failure. `status` and the run log say why one was queued or why it holds off."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
from contextlib import ExitStack
from pathlib import Path

from agent_runner import plan as P, plansync, state as S
from agent_runner.state import EV_SPARE, MERGE

TAG = '(spare)'
TAG_AT = re.compile(r'^\s*- \[.\] \*\*[^*]+\*\*\s*(?:\(follow-up, \w+\)\s*)?(?:\(alone\)\s*)?\(spare\)')
WINDOW = 24 * 3600   # s before the weekly reset in which a (spare) task may be queued
SESSION_CAP = 70     # % of the 5-hour session usage at or past which none is queued
STALE = 15 * 60      # s: a usage reading older than this is not trusted
PROPOSALS = 3        # unanswered (spare) proposals in a project at which none is queued
LOOK_EVERY = 60      # s between two looks of an idle run
LOOKED = [0.0]
SAID = ['']          # the last hold-off reason written to the run log, so it is said once
TEXT = (f'{TAG} Use spare limit: research one proposal for a yes or no, with the Claude usage left before the weekly '
        'reset. Check: one findings page that ends in one DECIDE with a recommendation.')


def on() -> bool:
    v = S.C.run.get('spare_limit')
    return v is True or v == 'now'


def tagged(line: str) -> bool:
    return bool(TAG_AT.match(line or ''))


def _reset_at(w) -> float | None:
    try:
        return dt.datetime.fromisoformat(str(w['resets_at']).replace('Z', '+00:00')).timestamp()
    except (TypeError, KeyError, ValueError):
        return None


def _pct(w) -> float | None:
    v = w.get('utilization') if isinstance(w, dict) else None
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


MAX_OPEN = 4         # (spare) tasks open at once per login, at most (F829b)


def pace(wpct: float, hours_left: float) -> int:
    """F829b: how many (spare) tasks may be open at once for one login, from the unused weekly % per hour left before
    the reset: under 0.3 %/h 1, under 1 %/h 2, under 5 %/h 3, else MAX_OPEN (30% used, 6 days left: 2; 60% left, 2 h: 4)."""
    rate = max(0.0, 100.0 - wpct) / max(hours_left, 0.1)
    return 1 if rate < 0.3 else 2 if rate < 1 else 3 if rate < 5 else MAX_OPEN


def verdict(use, at: float | None, now: float, caps: dict, busy=(), proposals: int = 0) -> tuple[bool, str]:
    """(may a (spare) task be queued, why) from the usage reading `use` read at `at`, the settings `caps`
    (weekly_max, session_max), `busy` (the open (spare) task of this login, '' for none) and this project's unanswered
    (spare) proposals. Unknown or stale usage queues nothing. With caps['spare_limit'] == 'now' the 24 h window
    is not asked; every other rule still holds."""
    if not isinstance(use, dict) or not at:
        return False, 'usage unknown'
    if now - at > STALE:
        return False, f'usage reading is {int((now - at) // 60)} min old'
    week = use.get('seven_day')
    wpct, reset = _pct(week), _reset_at(week) if isinstance(week, dict) else None
    if wpct is None or reset is None:
        return False, 'weekly usage unknown'
    if reset <= now:
        return False, 'the weekly window has reset'
    left = (reset - now) / 3600
    if caps.get('spare_limit') != 'now' and reset - now > WINDOW:  # F829a: "now" queues whatever the reset
        return False, f'weekly resets in {left:.0f} h, more than {WINDOW // 3600} h'
    wmax = caps.get('weekly_max', 90)
    if wpct >= wmax:
        return False, f'weekly usage {wpct:.0f}% is at weekly_max {wmax:.0f}%'
    smax = min(SESSION_CAP, caps.get('session_max', 90))
    sess = use.get('five_hour')
    spct = _pct(sess) if sess is not None else 0.0  # no live 5-hour window: no session use
    if spct is None:
        return False, 'session usage unknown'
    if spct >= smax:
        return False, f'session usage {spct:.0f}% is at {smax:.0f}%'
    open_ = [busy] if isinstance(busy, str) else list(busy)
    open_ = [b for b in open_ if b]
    most = pace(wpct, left)
    if len(open_) >= most:
        return False, (f'{open_[0]} is open for this login' if most == 1 else
                       f'{len(open_)} (spare) tasks are open for this login, the pace allows {most}')
    if proposals >= PROPOSALS:
        return False, f'{proposals} (spare) proposals wait for an answer'
    return True, (f'weekly resets in {left:.0f} h, weekly {wpct:.0f}%, session {spct:.0f}%, '
                  f'{len(open_) + 1} of {most} open')


# --- the reading and the claims: what other projects on this machine queued for the same login

def login() -> str:
    from agent_runner.watch_usage import usage_login
    return usage_login()


def reading() -> tuple[dict | None, float | None]:
    """The usage read again now (one fetch at most every USAGE_EVERY s per machine), and when it was fetched."""
    from agent_runner import watch_usage as W
    use = W.account_usage()
    try:
        at = float(json.loads(W.usage_file(login()).read_text(encoding='utf-8'))['at'])
    except (OSError, ValueError, KeyError, TypeError):
        at = None
    return use, at


def claims_file(who: str) -> Path:
    from agent_runner.watch_usage import usage_file
    return usage_file(who).with_name(f'spare-{who}.json')


def _open(ls: list[str], box: str, i: int) -> bool:
    """Is the task at ls[i] open: queued, running, or blocked on anything but a person."""
    return box == ' ' or (box == '~' and not P._on_person(ls, i))


def _task_box(todo: str, tid: str) -> str:
    """' ' when `tid` is open in the plan `todo` (see `_open`), else its checkbox, '' when it is not there."""
    try:
        ls = P.lines(Path(todo))
    except OSError:
        return ''
    return next((' ' if _open(ls, box, i) else box for _, box, t, _, i in P.iter_tasks(ls) if t.rstrip('.') == tid), '')


def _claims(f: Path) -> list[dict]:
    try:
        got = json.loads(f.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [c for c in got if isinstance(c, dict)] if isinstance(got, list) else []


def busy(f: Path) -> str:
    """The (spare) task still open (queued or running, not blocked or done) that a claim in `f` names, '' for none."""
    return next(iter(busy_all(f)), '')


def busy_all(f: Path) -> dict:
    """Every open (spare) task the claims in `f` name: {(root, tid): its name}."""
    return {(str(c.get('root', '')), str(c['tid'])): f'{TAG} task {c["tid"]} in {Path(str(c.get("root", "?"))).name}'
            for c in _claims(f) if c.get('tid') and _task_box(str(c.get('todo', '')), str(c.get('tid', ''))) == ' '}


def mine_all(ls: list[str]) -> list[str]:
    """The ids of this plan's open (spare) tasks."""
    return [t.rstrip('.') for _, box, t, _, i in P.iter_tasks(ls) if tagged(ls[i]) and _open(ls, box, i)]


def claim(f: Path, tid: str) -> None:
    keep = [c for c in _claims(f) if _task_box(str(c.get('todo', '')), str(c.get('tid', ''))) == ' ']
    keep.append({'tid': tid, 'root': str(S.ROOT), 'todo': str(S.ROOT / S.plan_rel('TODO.md')), 'at': time.time()})
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f'{f.name}.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(keep), encoding='utf-8')
    os.replace(tmp, f)


def _lock(f: Path):
    """Hold the claims of one login while one project checks and queues; None where flock is missing."""
    try:
        import fcntl
    except ImportError:
        return None
    f.parent.mkdir(parents=True, exist_ok=True)
    h = open(f.with_suffix('.lock'), 'a')
    fcntl.flock(h, fcntl.LOCK_EX)
    return h


def counts(ls: list[str]) -> tuple[str, int]:
    """(this plan's open, not blocked (spare) task or '', its (spare) proposals waiting on a person)."""
    mine, asked = '', 0
    for _, box, t, _, i in P.iter_tasks(ls):
        if not tagged(ls[i]):
            continue
        if _open(ls, box, i) and not mine:
            mine = f'{TAG} task {t.rstrip(".")}'
        elif box == '~' and P._on_person(ls, i):
            asked += 1
    return mine, asked


# --- the run's side

def note(ok: bool, why: str, tid: str = '') -> None:
    """Keep the last verdict for `status`, and say a new hold-off reason once in the run log."""
    try:
        Path(S.C.notes('spare.json')).write_text(json.dumps({'ok': ok, 'why': why, 'tid': tid, 'at': time.time()}),
                                                 encoding='utf-8')
    except OSError:
        pass
    if not ok and why != SAID[0]:
        S.log(f'spare_limit holds off: {why}')
    SAID[0] = '' if ok else why


def status_line() -> str:
    if S.C is None or not on():
        return ''
    try:
        got = json.loads(Path(S.C.notes('spare.json')).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return '  spare limit: not looked yet (looks when the run is idle)'
    if got.get('tid'):
        return f'  spare limit: queued {got["tid"]} ({got.get("why", "")})'
    return f'  spare limit holds off: {got.get("why", "?")}'


def tick(run) -> str:
    """The end of a tick: queue a (spare) task when `run` is idle and the rules hold. Its id, or ''."""
    if not on() or not run.idle_said or time.time() - LOOKED[0] < LOOK_EVERY:
        return ''
    LOOKED[0] = time.time()
    return queue(run.branch) if room(run) else ''


def room(run) -> bool:
    """F829b: `run` has an idle slot and nothing it may start, so a (spare) task preempts no queued work. Unlike
    audit.idle, sessions may be running (other (spare) tasks among them)."""
    from agent_runner import audit, exit_hook, loop, shared_tools
    from agent_runner.sched import pick
    if not getattr(run, 'procs', None):
        return audit.idle(run)
    if not run.idle_said or run.once or loop.PAUSED[0] or S.stopping() or run.waiting or exit_hook.busy():
        return False
    if len(run.procs) >= (getattr(loop, 'SLOTS', 1) or 1):
        return False
    return not shared_tools.pending(run.tried) and not pick(run.running, run.tried, run.branch)


def queue(branch: str, now: float | None = None) -> str:
    """Queue one (spare) research task when every rule holds. Committed in the main checkout as audit.queue commits,
    only when MERGE is free. The id, or ''."""
    if not on() or not MERGE.acquire(blocking=False):
        return ''
    hold = ExitStack()
    try:
        who = login()
        if not who:
            note(False, 'the Claude login cannot be told')
            return ''
        f = claims_file(who)
        if (h := _lock(f)) is not None:
            hold.callback(h.close)
        rel = S.plan_rel('TODO.md')
        if S.C.plan_external:
            hold.enter_context(plansync.locked(S.C))
            plansync.pull(S.C, force=True)
        elif S.git('branch', '--show-current').stdout.strip() != branch or \
                S.git('status', '--porcelain', '--', S.plan_rel('')).stdout.strip():
            note(False, 'the main checkout is off its branch or its plan has changes')
            return ''
        ls = P.lines(S.ROOT / rel)
        _, asked = counts(ls)
        open_ = busy_all(f)
        for t in mine_all(ls):
            open_.setdefault((str(S.ROOT), t), f'{TAG} task {t}')
        use, at = reading()
        ok, why = verdict(use, at, time.time() if now is None else now, S.C.run, list(open_.values()), asked)
        if not ok:
            note(False, why)
            return ''
        from agent_runner.audit import kind
        tid = P.add(kind(), f'{TEXT} | files: docs/spare/**', todo=S.ROOT / rel, pri='normal')
        if not S.commit_plan(f'Plan: {tid}, spare limit ({why})', rel):
            S.git('checkout', '-q', '--', rel)
            return ''
        claim(f, tid)
        S.log(f'queued {tid} (spare_limit: {why})', EV_SPARE, tid, why=why)
        note(True, why, tid)
        return tid
    finally:
        hold.close()
        MERGE.release()
