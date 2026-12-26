"""F847: project hooks (`[hooks]`): a project's own command, run in the main checkout on an event of the run.

`idle` runs once the run is idle and tasks have landed since it last ran; `merge` runs after a landing. Each runs in
the background, one at a time, holding LANDING: nothing moves the checkout under it, so a tested merge waits to land
while tasks and gates go on. What landed is read from events.jsonl past the place noted in <notes>/hooks.json, so a
restart runs nothing twice and misses nothing. The note is written before the command starts: a hook that fails, or
that a stop now ends, is not run again for the same commit."""
from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path

from agent_runner import config, freeze, main_clean, plan_concepts, state as S
from agent_runner.state import EV_LANDED, EV_PART

EVENTS = ('merge', 'idle')  # in this order when both are due
NOTE = 'hooks.json'  # {event: {'head': the commit it last ran at, 'at': how far events.jsonl was read then}}
TAIL = 20  # lines of a hook's output that go to the run log; all of it is in <notes>/hook-<event>.log
SAY = 'notify: '
GOING: list[threading.Thread] = []
WAITS: list[str] = []  # that a hook waits for a clean checkout was said


def busy() -> bool:
    """A hook still runs."""
    GOING[:] = [t for t in GOING if t.is_alive()]
    return bool(GOING)


def noted() -> dict:
    try:
        got = json.loads(S.C.notes(NOTE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in got.items() if isinstance(v, dict)} if isinstance(got, dict) else {}


def keep(note: dict) -> None:
    f = S.C.notes(NOTE)
    tmp = f.with_name(NOTE + '.tmp')
    tmp.write_text(json.dumps(note), encoding='utf-8')
    os.replace(tmp, f)


def landed(at: int) -> tuple[dict[str, str], int]:
    """({id: title} of the tasks landed past byte `at` of events.jsonl, oldest first; how far it was read)."""
    try:
        with open(S.C.notes('events.jsonl'), 'rb') as f:
            if at > os.fstat(f.fileno()).st_size:
                at = 0  # a new file
            f.seek(at)
            data = f.read()
    except OSError:
        return {}, 0
    data = data[:data.rfind(b'\n') + 1]  # a line still being written is read next time
    out: dict[str, str] = {}
    for line in data.decode('utf-8', 'replace').splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get('kind') in (EV_LANDED, EV_PART) and e.get('id'):
            out[e['id']] = ' '.join(str(e.get('title') or '').split())
    if '' in out.values():  # an event from a path that keeps no title
        names = plan_concepts.titles(S.C.done, S.C.todo, width=200)
        out = {tid: title or names.get(tid) or tid for tid, title in out.items()}
    return out, at + len(data)


def git(d: Path, *args: str) -> str:
    return S.git(*args, cwd=d).stdout.strip()


def tick(run) -> str:
    """The end of a tick: start the hook that is due, if any. Its event, or ''. Never stops the run."""
    try:
        return _tick(run)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        S.log(f'hooks: {type(e).__name__}: {e}; the run goes on')
        return ''


def _tick(run) -> str:
    cmds = {k: S.C.raw['hooks'][k] for k in EVENTS if S.C.raw['hooks'][k].strip()}
    note = noted()
    if not cmds and not note or busy():
        return ''
    kept = {k: v for k, v in note.items() if k in cmds}  # one turned off starts afresh when it is set again
    new = [k for k in cmds if k not in kept]
    if new:  # set just now: it goes by what lands from here on
        head, (_, at) = git(config.land_dir(S.C), 'rev-parse', run.branch), landed(0)
        kept.update({k: {'head': head, 'at': at} for k in new})
    if kept != note:
        keep(kept)
    if getattr(run, 'restart_due', False):  # the restart, and the merges it holds, would wait for it
        return ''
    for event, cmd in cmds.items():
        if event not in new and landed(kept[event].get('at', 0))[0] and (event == 'merge' or _idle(run)) \
                and start(event, cmd, run.branch):
            return event
    return ''


def _idle(run) -> bool:
    from agent_runner import audit
    return audit.idle(run)


def start(event: str, cmd: str, branch: str) -> bool:
    """Start `cmd` on a thread of its own, unless the checkout is not free or not clean yet: a later tick tries again."""
    if not main_clean.BUSY.acquire(blocking=False):  # the daily clean-up would delete what a hook builds
        return False
    if not S.LANDING.acquire(blocking=False):
        main_clean.BUSY.release()
        return False
    going = False
    try:
        d = config.land_dir(S.C)
        if why := unclean(d, branch):
            if not WAITS:
                WAITS.append(event)
                S.log(f'hook {event}: waits, {why}')
            return False
        WAITS.clear()
        note, head = noted(), git(d, 'rev-parse', 'HEAD')
        prev = note[event]['head']
        if head == prev:
            return False  # it ran at this commit; what landed is told at the next one
        titles, at = landed(note[event].get('at', 0))
        note[event] = {'head': head, 'at': at}
        keep(note)
        env = {**os.environ, 'AGENT_RUNNER_HEAD': head, 'AGENT_RUNNER_PREV': prev,
               'AGENT_RUNNER_LANDED': '\n'.join(titles.values()), 'AGENT_RUNNER_HOME': str(S.C.home)}
        t = threading.Thread(target=_go, args=(event, cmd, d, env), daemon=True, name=f'hook:{event}')
        GOING.append(t)
        t.start()
        going = True
        return True
    finally:
        if not going:
            _free()


def _free() -> None:
    S.LANDING.release()
    main_clean.BUSY.release()


def unclean(d: Path, branch: str) -> str:
    """Why the checkout `d` is not the shared branch as it landed; '' when it is. New files are no edit here: a hook's
    own output may be one."""
    if (cur := git(d, 'branch', '--show-current')) != branch:
        return f'the main checkout has {cur or "a detached HEAD"} out, not {branch}'
    files = git(d, 'status', '--porcelain', '--untracked-files=no').splitlines()
    return f'the main checkout has uncommitted edits ({len(files)} files)' if files else ''


def _go(event: str, cmd: str, d: Path, env: dict) -> None:
    try:
        why, line = _run(event, cmd, d, env)
    except Exception as e:  # noqa: BLE001 - never stops the run
        why, line = f'{type(e).__name__}: {e}', ''
    if freeze.STOPPER:  # a stop now ended it: LANDING stays held, so no waiting merge starts to land as the run exits
        return
    _free()
    try:
        if why:
            line = f'The {event} hook failed: {why}'
            S.log(f'hook {event}: `{cmd}` failed: {why}; the run goes on')
        said = push(line) if line else ''
        if said and not why:
            S.log(f'hook {event}: pushed "{line}" ({said})')
    except Exception as e:  # noqa: BLE001 - a push never stops the run
        S.log(f'hook {event}: could not push ({e})')


def _run(event: str, cmd: str, d: Path, env: dict) -> tuple[str, str]:
    """Run `cmd` in `d`: (why it failed or '', the line it asks to push or '')."""
    out, limit, t0 = S.C.notes(f'hook-{event}.log'), S.C.run['hooks_timeout'], time.time()
    S.log(f'hook {event}: `{cmd}` at {env["AGENT_RUNNER_HEAD"][:9]}')
    rc = None
    with open(out, 'w', encoding='utf-8') as f:  # a file, no pipe: what it leaves in the background holds nothing up
        try:
            rc = freeze.run(cmd, timeout=limit or None, shell=True, cwd=str(d), env=env, stdin=subprocess.DEVNULL,
                            stdout=f, stderr=subprocess.STDOUT).returncode
        except subprocess.TimeoutExpired:
            pass
    if freeze.STOPPER:
        return '', ''
    lines = [x.rstrip() for x in out.read_text(encoding='utf-8', errors='replace').splitlines() if x.strip()]
    if lines:
        S.log(f'hook {event}: its output (all of it: {out}):\n' + '\n'.join(f'  {x}' for x in lines[-TAIL:]))
    if rc is None:
        return f'ran past [run] hooks_timeout ({limit}s); stopped', ''
    if rc:
        return f'exit {rc}' + (f': {lines[-1].strip()[:200]}' if lines else ''), ''
    S.log(f'hook {event}: done in {int(time.time() - t0)}s')
    return '', lines[-1][len(SAY):].strip() if lines and lines[-1].startswith(SAY) else ''


def push(line: str) -> str:
    """`line` to the person's home screen app, as `agent-runner notify` sends it; its plain answer."""
    from agent_runner import web_push
    from agent_runner.home import config_dir
    return web_push.notify(line, [S.C.notes(web_push.FILE), config_dir() / f'home-{web_push.FILE}'],
                           title=S.project() or 'agent-runner')[1]
