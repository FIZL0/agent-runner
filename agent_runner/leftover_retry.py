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
    r = _read().get(tid) or {}
    rec = str(r.get('saved') or '')
    if r.get('fresh'):  # B1298b: the person chose to start over
        return (f'The person chose to start this task over: earlier sessions saved uncommitted work on '
                f'{", ".join(refs)}, but do not use it; do the task from the main branch.\n')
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
        elif r.get('asked'):  # B1298b: the person answered: do what the answer says
            answered(tid, r, branch)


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


def later_landings(tid: str, refs: list[str], branch: str) -> list[tuple[str, str]]:
    """B1311: the (task, short commit) of other tasks that landed on `branch` after each saved ref's merge base,
    touching a file that ref changed: their work may cover what the ref holds."""
    out: list[tuple[str, str]] = []
    for ref in refs:
        base = git('merge-base', branch, ref).stdout.strip()
        if not base:
            continue
        files = [f for f in git('diff', '--name-only', '--no-renames', '-z', base, ref).stdout.split('\0') if f]
        if not files:
            continue
        log_ = git('log', '--no-merges', '--format=%h %s', f'{base}..{branch}', '--', *files).stdout
        for ln in log_.splitlines():
            sha, _, subj = ln.partition(' ')
            m = re.match(r'([A-Z]+\d+[a-z]?)\b', subj)
            if m and m.group(1) != tid and m.group(1) not in (t for t, _ in out):
                out.append((m.group(1), sha))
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
            try:
                others = later_landings(tid, refs, branch)
            except Exception:  # noqa: BLE001
                others = []
            text = (f'Bring in the rest of {tid}: its sessions saved work that is not on {branch}, on '
                    f'{", ".join(refs)} (`git diff {branch} {refs[0]}`); check it and land what is still wanted')
            if others:  # B1311: another task may have done that work its own way: compare first
                text += (f'. Other tasks landed on the same files after it was saved: '
                         f'{", ".join(f"{t} ({c})" for t, c in others)}; compare with them first, and when they '
                         f'cover it, end as done with no change (do not redo or half-revert their work)')
            new = P.add(kind, text, todo=todo, done=S.ROOT / drel, pri='low' if others else 'normal')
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
        title = _job_title(tid, P.lines(S.ROOT / rel))
        write_ask(tid, title, saved, tries, branch, _purpose(tid, P.lines(S.ROOT / rel)))  # B1298b
        P.block(tid, f'DECIDE: {question(title)} [{" / ".join(ANSWERS)}]', todo=S.ROOT / rel, after=[],
                keep_ask=True)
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


# --- B1298b: the question explains itself, and each answer does what it says -------------------------------------

PICK, FRESH, DROP = 'Pick up from the saved work', 'Start over', 'Drop the job'
ANSWERS = (PICK, FRESH, DROP)


def question(title: str) -> str:
    """The card's line: plain words, no task ids or branch names."""
    return f'Finish the job "{title}" from the work its sessions saved but never committed?'


def _job_title(tid: str, ls: list[str]) -> str:
    from agent_runner.plan_concepts import short_title
    try:
        i = P._find(ls, tid)
    except SystemExit:
        return 'this job'
    m = P.ITEM.match(ls[i])
    rest = ls[i][m.end():] if m else ls[i]
    rest = re.sub(r'^\s*\*\*[^*]+\*\*\s*', '', rest)
    return _plain(short_title(rest, 70)) or 'this job'


def _plain(t: str) -> str:
    """`t` without task ids or branch names, for a person."""
    t = re.sub(r'\b(?:leftover|wip|task)/\S+', 'the saved work', t)
    t = re.sub(r'\(?\b[A-Z]\d+[a-z]*\b\)?:?\s*', '', t)
    return ' '.join(t.split()).strip(' ,;:')


def _purpose(tid: str, ls: list[str]) -> str:
    """What the job is for: its plan line's text, plain, in a few sentences."""
    try:
        i = P._find(ls, tid)
    except SystemExit:
        return ''
    m = P.ITEM.match(ls[i])
    rest = re.sub(r'^\s*\*\*[^*]+\*\*\s*', '', ls[i][m.end():] if m else ls[i]).split(' | ')[0]
    rest = _plain(re.sub(r'[*`]', '', rest))
    return rest if len(rest) <= 400 else rest[:400].rsplit(' ', 1)[0] + '…'


def endings(tid: str, n: int) -> list[str]:
    """Why each of `tid`'s last `n` sessions ended, from the run's event log (its own last words when it left some)."""
    out = []
    try:
        with open(S.C.notes('events.jsonl'), encoding='utf-8') as f:
            for line in f:
                if f'"{tid}"' not in line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get('id') != tid:
                    continue
                k = e.get('kind')
                if k == 'started':
                    out.append('')
                elif k in ('finished', 'stalled', 'parked', 'no commits'):
                    why = str(e.get('summary') or e.get('why') or e.get('text') or '').strip()
                    if out and not out[-1]:
                        out[-1] = why
                    else:
                        out.append(why)
    except OSError:
        pass
    out = out[-n:] if n else []
    return [w or 'it ended without saying why' for w in out]


def how_much(saved: str, branch: str) -> str:
    """'3 files, 120 lines added, 4 removed' for the work on `saved` that `branch` does not have."""
    base = git('merge-base', branch, saved).stdout.strip()
    stat = git('diff', '--shortstat', base or branch, saved).stdout.strip() if base or branch else ''
    nums = dict((w, int(n)) for n, w in re.findall(r'(\d+) (file|insertion|deletion)', stat))
    if not nums:
        return 'no changed files'
    f, a, d = nums.get('file', 0), nums.get('insertion', 0), nums.get('deletion', 0)
    return f'{f} file{"s" * (f != 1)} changed, {a} line{"s" * (a != 1)} added, {d} removed'


def write_ask(tid: str, title: str, saved: str, tries: int, branch: str, purpose: str = '') -> dict:
    """The ask file under Needs you: what the job is for, what happened, what is saved, and the three answers."""
    from agent_runner.asks import ask_file
    try:
        amount = how_much(saved, branch)
    except Exception:  # noqa: BLE001  (the card never fails on this)
        amount = 'some changed files'
    ends = endings(tid, tries)
    details = ([f'What the job is for: {purpose}'] if purpose else []) + \
        [f'Each of its last {tries} sessions ended with work left uncommitted; the run saved that work.']
    details += [f'Session {i}: {w}' for i, w in enumerate(ends, 1)]
    details.append(f'Saved: {amount}.')
    d = {
        'summary': f'The job "{title}" ran {tries} times and each session stopped before committing its work. '
                   f'The work is saved ({amount}).',
        'where': 'Needs you',
        'details': details,
        'options': [
            {'name': PICK, 'rec': True, 'plus': 'Keeps what the sessions already did; the next one only finishes it.',
             'minus': 'If the saved work is what keeps going wrong, it may stop again.',
             'why': 'Most of the job is usually done; finishing it is quickest.'},
            {'name': FRESH, 'plus': 'A clean try that does not carry over a half-done mistake.',
             'minus': 'The saved work is not used (it stays saved), and the job is done again from the start.'},
            {'name': DROP, 'plus': 'Nothing more is spent on a job that is no longer wanted.',
             'minus': 'The job is closed undone; the saved work is kept but nothing lands.'},
        ],
    }
    try:
        f = ask_file(tid, S.C)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(d, indent=1), encoding='utf-8')
    except OSError as e:
        log(f'{tid}: could not write the leftover ask file ({e})')
    return d


def chosen(text: str) -> str:
    """Which of the three answers the person's reply in `text` (a task's block) is: PICK, FRESH, DROP or ''. An
    answer's own words win; else one plain word that names only one of them; an unclear reply is ''."""
    said = text.rsplit(' — ', 1)[-1].lower() if ' — ' in text else ''
    named = [a for a in ANSWERS if a.lower() in said]
    if len(named) == 1:
        return named[0]
    hits = {a for a, words in ((PICK, ('pick up', 'saved work', 'finish')), (FRESH, ('start over', 'fresh', 'scratch')),
                               (DROP, ('drop',))) if any(w in said for w in words)}
    return hits.pop() if len(hits) == 1 and not re.search(r"\b(don'?t|do not|never|not)\b", said) else ''


def answered(tid: str, r: dict, branch: str) -> str:
    """B1298b: the person answered our question on `tid` (it is open again): do what the answer says. Drop: the task
    is dropped; Start over: the next brief says to leave the saved work aside; Pick up (or anything else): the next
    brief starts from it. Returns the answer acted on ('' while unanswered)."""
    ls = P.lines(S.ROOT / plan_rel('TODO.md'))
    try:
        i = P._find(ls, tid)
    except SystemExit:
        return ''
    if P.ITEM.match(ls[i]).group(2) != ' ':
        return ''  # still blocked: not answered yet
    pick = chosen(' '.join(P._item_block(ls, i))) or PICK
    saved = str(r.get('saved') or '')
    if pick == DROP:
        from agent_runner.plan_drop import drop
        rel, drel = plan_rel('TODO.md'), plan_rel('DONE.md')
        if not MERGE.acquire(blocking=False):
            return ''
        try:
            drop(tid, 'you chose to drop it (its sessions kept stopping before committing)', todo=S.ROOT / rel,
                 done=S.ROOT / drel)
            if not commit_plan(f'Plan: drop {tid}, as you answered', rel, drel):
                if not S.C.plan_external:
                    git('checkout', '-q', '--', rel, drel)
                return ''
        finally:
            MERGE.release()
        _forget(tid)
    else:
        with _LOCK:
            d = _read()
            d[tid] = {'runs': 0, 'saved': saved, **({'fresh': True} if pick == FRESH else {})}
            _write(d)
    log(f'{tid}: you answered "{pick}" about its saved work', tid=tid)
    return pick
