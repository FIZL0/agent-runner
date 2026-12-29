"""F780 (issue #12): a task whose session ended with work left uncommitted (the runner saved it on leftover/<ID> or
wip/<ID>) goes back in the pool, up to `[run] retries` times, and its next brief says to start from that branch.
After the last retry it is blocked under Needs you, so the run never goes idle on finished work nobody sees."""

from __future__ import annotations

import json
import os
import re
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


def retrying(tid: str) -> bool:
    """B1117: `tid` is back in the pool on a leftover retry (its last session saved work): no_commits does not
    count that run, so the retries run in full and this module's own block asks the person."""
    r = _read().get(tid) or {}
    return bool(r.get('runs')) and not r.get('ask') and not r.get('asked')


def _saved(tid: str) -> list[str]:
    """The leftover/<tid> and wip/<tid> branches (and -2, -3 …) the runner saved."""
    refs = git('for-each-ref', '--format=%(refname:short)', f'refs/heads/leftover/{tid}',
               f'refs/heads/leftover/{tid}-*', f'refs/heads/wip/{tid}', f'refs/heads/wip/{tid}-*').stdout.split()
    return [r for r in refs if re.fullmatch(rf'(leftover|wip)/{re.escape(tid)}(-\d+)?', r)]


def brief_line(tid: str) -> str:
    """The brief's words for a task with a saved leftover or wip branch ('' for none)."""
    try:
        refs = _saved(tid)
    except Exception:  # noqa: BLE001  (a brief never fails on this)
        refs = []
    if not refs:
        return ''
    rec = str((_read().get(tid) or {}).get('saved') or '')
    newest = rec if rec in refs else max(
        refs, key=lambda r: (int(r.split('/', 1)[1][len(tid) + 1:] or 1), r.startswith('wip/')))
    return (f'An earlier session on this task left its work uncommitted; the runner saved it on {newest} '
            f'(`git diff HEAD {newest}`). Start from it: bring its files over (`git checkout {newest} -- <files>`), '
            f'check them, and finish; do not redo the work.\n')


def tick(branch: str) -> None:
    """Each tick of the run: forget tasks no longer open, and block on a person the ones past their last retry."""
    if not (d := _read()):
        return
    ids = P.open_ids(plan_text(branch))
    with _LOCK:
        d = _read()
        gone = {t: d.pop(t) for t in list(d) if t not in ids}
        if gone:
            _write(d)
    for tid, r in gone.items():  # B1298a: closed by its landing: work saved beyond it becomes a follow-up
        if _landed(tid, branch):
            _settle(tid, r, branch, tick_it=False)
    for tid, r in list(d.items()):
        if _landed(tid, branch):  # B1298a: its work landed: no question, and one already asked is settled
            if r.get('ask') or r.get('asked'):
                _settle(tid, r, branch, tick_it=True)
        elif r.get('ask') and not _queued(tid):  # B1298a: one in the merge queue waits for its landing
            _block(tid, r, branch)


def _queued(tid: str) -> bool:
    """B1298a: `tid`'s `done` passed and its work waits in the merge queue (its tick waits for the merge)."""
    return (plansync.ticks(S.C) / tid).exists()


def _landed(tid: str, branch: str) -> bool:
    from agent_runner.no_commits import landed
    try:
        return landed(tid, branch)
    except Exception:  # noqa: BLE001  (a tick never fails on this)
        return False


def beyond(tid: str, branch: str) -> list[str]:
    """B1298a: the saved leftover/wip branches of `tid` holding a file that differs from `branch` (work not on it)."""
    out = []
    for ref in _saved(tid):
        base = git('merge-base', branch, ref).stdout.strip()
        files = [f for f in git('diff', '--name-only', '--no-renames', '-z', base, ref).stdout.split('\0') if f] \
            if base else ['?']
        if base and not files:
            continue
        if not base or git('diff', '--quiet', branch, ref, '--', *files).returncode:
            out.append(ref)
    return out


def _settle(tid: str, r: dict, branch: str, tick_it: bool) -> bool:
    """B1298a: `tid`'s work landed on `branch`: tick it if still open (an ask of ours is settled with it), and file
    the saved work not on `branch` as a follow-up naming its branch, so it is never lost and never a question."""
    if not MERGE.acquire(blocking=False):
        return False
    hold = ExitStack()
    hold.callback(MERGE.release)
    with hold:
        if S.C.plan_external:
            hold.enter_context(plansync.locked(S.C))
            plansync.pull(S.C, force=True)
        rel, drel = plan_rel('TODO.md'), plan_rel('DONE.md')
        if not S.C.plan_external and (git('status', '--porcelain', '--', rel, drel).stdout.strip() or
                                      git('branch', '--show-current').stdout.strip() != branch):
            return False
        todo = S.ROOT / rel
        ticked = tick_it and tid in P.open_ids(P.lines(todo))
        if ticked:
            P.tick(tid, todo=todo, done=S.ROOT / drel)
        try:
            refs = beyond(tid, branch)
        except Exception:  # noqa: BLE001
            refs = []
        new = ''
        if refs:
            kind = tid[:1].upper() if tid[:1].isalpha() else 'B'
            new = P.add(kind, f'Bring in the rest of {tid}: its sessions saved work that is not on {branch}, on '
                        f'{", ".join(refs)} (`git diff {branch} {refs[0]}`); check it and land what is still wanted',
                        todo=todo, done=S.ROOT / drel, pri='normal')
        if ticked or new:
            what = ' and '.join(x for x in (f'tick {tid}, its work landed' if ticked else '',
                                            f'file {new} for its saved work' if new else '') if x)
            if not commit_plan(f'Plan: {what}', rel, drel):
                if not S.C.plan_external:
                    git('checkout', '-q', '--', rel, drel)
                return False
        if ticked:
            (plansync.ticks(S.C) / tid).unlink(missing_ok=True)
        _forget(tid)
        log(f'{tid}: its work landed on {branch}; no question about its saved work'
            + (f', filed as {new}' if new else ''), tid=tid)
        return True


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
        if _queued(tid) or _landed(tid, branch):  # B1298a: its work is in the merge queue or landed
            return False
        saved = str(r.get('saved') or f'leftover/{tid}')
        tries = int(r.get('runs') or 0) + 1
        P.block(tid, f'DECIDE: Finish {tid} from its saved work on {saved}? Its sessions ended {tries} times '
                f'without committing [Start it again / Drop it]', todo=S.ROOT / rel, after=[])
        if not commit_plan(f'Plan: block {tid}, its work left uncommitted {tries} times', rel):
            if not S.C.plan_external:
                git('checkout', '-q', '--', rel)
            return False
        with _LOCK:  # B1298a: kept as asked, so a landing afterwards settles the ask
            d = _read()
            d[tid] = {'runs': r.get('runs') or 0, 'saved': saved, 'asked': True}
            _write(d)
        why = f'its sessions left work uncommitted {tries} times (on {saved})'
        note(f'{tid}: LEFT FOR A HUMAN — {why}; blocked on a person')
        log(f'{tid}: LEFT FOR A HUMAN — {why}; blocked on a person', EV_LEFT, tid, why=why)
        return True
