"""F780 (issue #12): a task whose session ended with work left uncommitted (the runner saved it on leftover/<ID> or
wip/<ID>) goes back in the pool, up to `[run] retries` times, and its next brief says to start from that branch.
After the last retry it is blocked under Needs you, so the run never goes idle on finished work nobody sees."""

from __future__ import annotations

import json
import os
import threading
from contextlib import ExitStack
from pathlib import Path

from agent_runner import plan as P, plansync
from agent_runner import state as S
from agent_runner.state import commit_plan, EV_LEFT, git, log, MERGE, note, plan_rel, plan_text

_LOCK = threading.Lock()


def _file() -> Path:
    return S.C.notes('leftover-retries.json')


def _read() -> dict[str, dict]:
    """{task: {'runs': retries given so far, 'saved': the newest branch, 'ask': True once a person is due}}."""
    try:
        d = json.loads(_file().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {t: r for t, r in d.items() if isinstance(r, dict)} if isinstance(d, dict) else {}


def _write(d: dict[str, dict]) -> None:
    tmp = _file().with_suffix('.json-tmp')
    try:
        tmp.write_text(json.dumps(d, indent=1), encoding='utf-8')
        os.replace(tmp, _file())
    except OSError as e:
        log(f'could not note the leftover retries ({e})')


def limit() -> int:
    try:
        return max(0, int(S.C.run.get('retries', 2)))
    except (TypeError, ValueError):
        return 2


def again(tid: str, saved: str | None) -> bool:
    """The session on `tid` ended and the runner saved its uncommitted work on `saved` ('' or None: nothing saved).
    True when the task goes back in the pool for another try; False otherwise (a person is due after the last)."""
    if not saved:
        _forget(tid)  # B1117: a run that saved nothing hands the task back to no_commits' count
        return False
    with _LOCK:
        d = _read()
        r = d.get(tid) or {}
        runs = r.get('runs') if isinstance(r.get('runs'), int) else 0
        if runs < limit():
            d[tid] = {'runs': runs + 1, 'saved': saved}
            _write(d)
            log(f'{tid}: its session left work on {saved}; back in the pool (retry {runs + 1} of {limit()}), '
                f'the next session starts from there', tid=tid)
            return True
        d[tid] = {'runs': runs, 'saved': saved, 'ask': True}
        _write(d)
    return False


def brief_line(tid: str) -> str:
    """The brief's words for a task with a saved leftover branch ('' for none)."""
    from agent_runner.part_landed import leftovers
    try:
        refs = leftovers(tid) + _wips(tid)
    except Exception:  # noqa: BLE001  (a brief never fails on this)
        refs = []
    if not refs:
        return ''
    saved = (_read().get(tid) or {}).get('saved')
    # B1117: the save this retry is for, when the record names one; else the newest by number
    newest = saved if saved in refs else max(refs, key=lambda r: (int(r.rpartition(tid)[2][1:] or 1),
                                                                   r.startswith('wip/')))
    return (f'An earlier session on this task left its work uncommitted; the runner saved it on {newest} '
            f'(`git diff HEAD {newest}`). Start from it: bring its files over (`git checkout {newest} -- <files>`), '
            f'check them, and finish; do not redo the work.\n')


def _wips(tid: str) -> list[str]:
    """The wip/<tid> branches (and -2, -3 …) the runner saved a session's work on (B1117)."""
    import re
    refs = git('for-each-ref', '--format=%(refname:short)', f'refs/heads/wip/{tid}',
               f'refs/heads/wip/{tid}-*').stdout.split()
    return [r for r in refs if re.fullmatch(rf'wip/{re.escape(tid)}(-\d+)?', r)]


def pending(tid: str) -> bool:
    """True while `tid`'s saved work is in this module's hands (retrying, or its ask due): no_commits leaves it be."""
    return tid in _read()


def tick(branch: str) -> None:
    """Each tick of the run: forget tasks no longer open, and block on a person the ones past their last retry."""
    if not (d := _read()):
        return
    ids = P.open_ids(plan_text(branch))
    with _LOCK:
        d = _read()
        gone = [t for t in d if t not in ids]
        for t in gone:
            d.pop(t)
        if gone:
            _write(d)
    for tid, r in list(d.items()):
        if r.get('ask'):
            _block(tid, r, branch)


def _forget(tid: str) -> None:
    with _LOCK:
        d = _read()
        if d.pop(tid, None) is not None:
            _write(d)


def _block(tid: str, r: dict, branch: str) -> bool:
    if not MERGE.acquire(blocking=False):
        return False
    hold = ExitStack()
    hold.callback(MERGE.release)
    with hold:
        if S.C.plan_external:
            hold.enter_context(plansync.locked(S.C))
            plansync.pull(S.C, force=True)
        rel = plan_rel('TODO.md')
        if not S.C.plan_external and (git('status', '--porcelain', '--', rel).stdout.strip() or
                                      git('branch', '--show-current').stdout.strip() != branch):
            return False
        if tid not in P.open_ids(P.lines(S.ROOT / rel)):
            _forget(tid)
            return False
        saved = str(r.get('saved') or f'leftover/{tid}')
        tries = int(r.get('runs') or 0) + 1
        P.block(tid, f'DECIDE: Finish {tid} from its saved work on {saved}? Its sessions ended {tries} times '
                f'without committing [Start it again / Drop it]', todo=S.ROOT / rel, after=[])
        if not commit_plan(f'Plan: block {tid}, its work left uncommitted {tries} times', rel):
            if not S.C.plan_external:
                git('checkout', '-q', '--', rel)
            return False
        _forget(tid)
        why = f'its sessions left work uncommitted {tries} times (on {saved})'
        note(f'{tid}: LEFT FOR A HUMAN — {why}; blocked on a person')
        log(f'{tid}: LEFT FOR A HUMAN — {why}; blocked on a person', EV_LEFT, tid, why=why)
        return True
