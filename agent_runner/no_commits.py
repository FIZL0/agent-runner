"""B774: a task whose runs end with no commits stops looping: two in a row, with its own plan text the same at both
ends, and it is blocked under Needs you with what its last session said."""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from contextlib import ExitStack
from pathlib import Path

from agent_runner import plan_concepts
from agent_runner import plan as P, plansync
from agent_runner import state as S
from agent_runner.state import commit_plan, EV_LEFT, git, log, MERGE, note, plan_rel, plan_text

LIMIT = 2       # runs in a row that end with no commits before a person is asked
SAID_MAX = 240  # characters of the last session's words in the block
_LOCK = threading.Lock()  # the merge threads and the loop both write the record


def _file() -> Path:
    return S.C.notes('no-commits.json')


def _read() -> dict[str, dict]:
    """{task: {'runs', 'plan' (its mark then), 'said'}} of the tasks whose last run ended with no commits."""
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
        log(f'could not note the tasks that ended with no commits ({e}); they may start again')


def _open_marks(branch: str) -> dict[str, str]:
    """{open task: a mark of all the plan says to it: its lines, its long form and what it was told}. Where its lines
    stand does not count."""
    ls, out = plan_text(branch), {}
    for _, box, tid, _, i in P.iter_tasks(ls):
        if box != ' ':
            continue
        text = '\n'.join(P._item_block(ls, i)).strip()
        for f in (P.long_form(S.C.plan_dir, tid), plan_concepts.told_file(S.C, tid)):
            try:
                text += '\0' + f.read_text(encoding='utf-8', errors='replace')
            except OSError:
                text += '\0'
        out[tid] = hashlib.sha256(text.encode()).hexdigest()
    return out


def ended(tid: str, said: str, branch: str) -> None:
    """A slot's session on `tid` ended with no commits, its last words `said`. One that closed or blocked its task
    (a plan outside the repo) did its work."""
    from agent_runner import leftover_retry
    if leftover_retry.retrying(tid):  # B1117: it saved work and goes back on a retry; that module asks after
        forget(tid)
        return
    mark = _open_marks(branch).get(tid)
    with _LOCK:
        d = _read()
        old = d.pop(tid, None)
        if mark:
            runs = old['runs'] + 1 if old and old.get('plan') == mark and isinstance(old.get('runs'), int) else 1
            d[tid] = {'runs': runs, 'plan': mark, 'said': plain(said)}
            if (plansync.ticks(S.C) / tid).exists():  # B1020: its `done` passed, its tick waits for a merge
                d[tid]['done'] = True
            elif covered(said):  # B1195: its fix is on main already (another task's): close it, ask nobody
                d[tid]['done'] = d[tid]['covered'] = True
        if old or mark:
            _write(d)


def forget(tid: str) -> None:
    """`tid` has commits, or is no longer open: its runs with none are no longer in a row."""
    with _LOCK:
        d = _read()
        if d.pop(tid, None) is not None:
            _write(d)


def reopened(tid: str, c) -> None:
    """`tid` of project `c`'s plan was unblocked, maybe with no run up: forget it, as `forget` does. Takes
    the project, since a plan command has no run's state."""
    f = c.notes('no-commits.json')
    with _LOCK:
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
            if isinstance(d, dict) and d.pop(tid, None) is not None:
                tmp = f.with_suffix('.json-tmp')
                tmp.write_text(json.dumps(d, indent=1), encoding='utf-8')
                os.replace(tmp, f)
        except (OSError, ValueError):
            return


def stuck(branch: str) -> dict[str, dict]:
    """The open tasks that LIMIT runs in a row ended with no commits, unchanged in the plan since: none may start."""
    d = {t: r for t, r in _read().items()
         if r.get('done') or isinstance(r.get('runs'), int) and r['runs'] >= LIMIT}
    if not d:
        return {}
    marks = _open_marks(branch)
    return {t: r for t, r in d.items() if marks.get(t) == r.get('plan')}


def plain(said: str) -> str:
    """A session's words on a plan line: nothing the plan would read as its own mark (a field, a tag, a wait, a block,
    buttons), and short."""
    s = re.sub(r'[()\[\]]', '', said).replace('|', '/').replace('"', "'")
    s = re.sub(r'\s*[—–]\s*', ' - ', s)
    s = re.sub(r'\b(BLOCKED|DECIDE|CONFIRM|CONCEPT):', lambda m: m[1].lower(), s)
    s = ' '.join(s.split())
    return s if len(s) <= SAID_MAX else s[:SAID_MAX].rstrip() + '…'


def tick(branch: str) -> None:
    """Each tick of the run: forget the tasks that closed or blocked (reopened, they count afresh), and block the
    stuck ones on a person, committed as `sched.block_parked` commits; one that cannot be now is tried again next
    tick."""
    if not (d := _read()):
        return
    marks = _open_marks(branch)
    for tid in d:
        if tid not in marks:
            forget(tid)
    for tid, r in stuck(branch).items():
        _block(tid, r, branch)


def landed(tid: str, branch: str) -> bool:
    """B1020: a commit of `tid`'s own (its subject starts with its id) is already on `branch`."""
    pat = re.compile(rf'^{re.escape(tid)}\b(?![.\w])')
    return any(pat.match(s) for s in git('log', '--format=%s', f'--grep=^{tid}', branch).stdout.splitlines())


_COVERED = re.compile(
    r"\b(?:already|was)\s+(?:on|in|landed\s+on|merged\s+(?:in)?to|fixed\s+on)\s+(?:the\s+)?main\b"
    r"|\b(?:already|was)\s+(?:landed|merged|fixed|done|covered)\b"
    r"|\bcovered\s+(?:by|on)\b", re.I)
_NOT = re.compile(r"\b(?:not|isn't|wasn't|never|no longer)\b[^.;]{0,20}\b(?:on|in|landed|merged|fixed|covered)\b",
                  re.I)


def covered(said: str) -> bool:
    """B1195: a session ended with no commits saying its task's change is already on main (landed with another
    task): the task is closed as covered, not asked about."""
    return bool(said and _COVERED.search(said) and not _NOT.search(said))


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
        if tid not in stuck(branch):  # edited, closed or blocked meanwhile
            return False
        if tid not in P.open_ids(P.lines(S.ROOT / rel)):
            return False  # the main checkout is behind the remote
        said = str(r.get('said') or '')
        if r.get('done') or landed(tid, branch):  # B1020: its work is there already: tick it, ask nobody
            P.tick(tid, todo=S.ROOT / rel, done=S.ROOT / plan_rel('DONE.md'))
            how = 'covered: its fix already' if r.get('covered') else 'its work already'
            if not commit_plan(f'Plan: tick {tid}, {how} on {branch}', rel, plan_rel('DONE.md')):
                if not S.C.plan_external:
                    git('checkout', '-q', '--', rel, plan_rel('DONE.md'))
                return False
            (plansync.ticks(S.C) / tid).unlink(missing_ok=True)
            forget(tid)
            log(f'{tid}: its work is already on {branch} and its sessions end with no commits: ticked', tid=tid)
            return True
        P.block(tid, f'DECIDE: {tid} ended {r["runs"]} times in a row with no commits: change it, start it again or '
                'drop it? ' + (f'Its last session said: "{said}"' if said else 'Its last session left no words.'),
                todo=S.ROOT / rel, after=[])
        if not commit_plan(f'Plan: block {tid}, {r["runs"]} runs in a row with no commits', rel):
            if not S.C.plan_external:
                git('checkout', '-q', '--', rel)
            return False
        forget(tid)
        why = f'{r["runs"]} runs in a row ended with no commits'
        note(f'{tid}: LEFT FOR A HUMAN — {why}; blocked on a person')
        log(f'{tid}: LEFT FOR A HUMAN — {why}; blocked on a person instead of starting it again', EV_LEFT, tid, why=why)
        return True


# B858: a session the model API turned away (an HTTP 400, invalid_request_error) did no work on its task: the setup
# (provider, agent version) or the session's own request (B1223: an oversized screenshot) is wrong. B1223: it fails
# only that task, counted like a run with no commits; the run never pauses for it.
_API_ERR = re.compile(r'API Error:\s*4(?!29)\d\d|invalid_request_error'
                      r'|API Error:.{0,300}?(safeguards flagged|violate[sd]? our Usage Policy)', re.I | re.S)
SETUP_SAID: list[str] = []  # the setup problems already put under Needs you by this run


def api_error(said: str) -> bool:
    """`said`, a session's last words, is the model API refusing its request, not the agent's own words."""
    return bool(said and _API_ERR.search(said))


def session_setup(sid: str) -> tuple[str, str]:
    """(agent version, model) session `sid`'s transcript names; '' for what it does not."""
    version = model = ''
    if not sid or sid == '(unknown)':
        return version, model
    try:
        from agent_runner.slots import entries
        for d in entries(sid, skip_bad=True):
            version = str(d.get('version') or version)
            m = d.get('message')
            model = str(m.get('model') or model) if isinstance(m, dict) else model
    except Exception:  # noqa: BLE001 - a transcript we cannot read still pauses the run
        pass
    return version, model


_IMAGE_ERR = re.compile(r'image_dimensions_too_large|image[^"]{0,40}(too large|exceeds|dimensions)', re.I)


def image_too_large(said: str) -> bool:
    """`said` is the model API refusing an image in the session (a screenshot over its pixel limit)."""
    return bool(said and _IMAGE_ERR.search(said))


def setup_problem(tid: str, said: str, sid: str = '', branch: str = '') -> None:
    """`tid`'s session ended on an API refusal. B1223: that fails only `tid`, never the run: it counts as one of its
    runs with no commits (the next run is a fresh session, so an oversized image is not sent again), and when it
    keeps happening the usual no-commits block asks under Needs you with the API's words. The run never pauses."""
    from agent_runner import fallback as FB
    if image_too_large(said):
        said = ('the model API refused an image over its size limit (a screenshot too big); take screenshots '
                'smaller (under 8000 px a side) or leave them out. The API said: ' + said)
    try:
        ended(tid, said, branch or S.default_branch())
    except (Exception, SystemExit) as e:  # noqa: BLE001 - counting must never stop the loop
        log(f'{tid}: could not count the API refusal: {e}')
    version, model = session_setup(sid)
    try:
        provider = FB.provider(model) if model else ''
    except Exception:  # noqa: BLE001
        provider = ''
    msg = plain(said)
    detail = '; '.join(x for x in (
        f'provider {provider}' if provider else '', f'model {model}' if model else '',
        f'agent version {version}' if version else '', f'the API said: "{msg}"') if x)
    detail += f'. Only {tid} is affected; the run goes on, and {tid} goes under Needs you if it keeps happening.'
    log(f'{tid}: the model API refused the session ({detail})', tid=tid)
    SETUP_SAID.append(msg)
