"""App user, part 2 (F824a): queue an app-use pass by itself, as `audit` queues an audit. Once `[app_user] every`
changes have landed since the last pass (never when none landed, never for a project with no `[app_user]` block), the
idle run adds an `(app use)` task naming those changes' files plus one everyday task, logs an event and a status line."""
from __future__ import annotations

import time
from contextlib import ExitStack

from agent_runner import app_user, audit
from agent_runner import plan as P, plansync, state as S
from agent_runner.state import EV_APP_USE, EV_LANDED, EV_PART, MERGE

LOOKED = [0.0]
NAMED = 40  # files a pass's text names at most
SKIP = ('plan/', 'journal/', 'CHANGELOG.md')


def settings() -> dict | None:
    """The project's `[app_user]` settings, or None: no pass."""
    f = getattr(S.C, 'file', None)
    return app_user.read(f) if f else None


def since_last(evs: list[dict]) -> tuple[str, list[str]]:
    """The time of the last pass the run queued ('' for none) and the ids landed after it, oldest first."""
    since = max([''] + [e['time'][:19] for e in evs if e.get('kind') == EV_APP_USE])
    ids = dict.fromkeys(e['id'] for e in evs if e.get('kind') in (EV_LANDED, EV_PART) and e.get('id')
                        and e['time'][:19] > since)
    return since, list(ids)


def changed_files(branch: str, since: str) -> list[str]:
    """Files the commits on `branch` after `since` changed, newest first, without plan and journal files."""
    args = ['log', '--format=', '--name-only', branch] + ([f'--since={since}'] if since else ['-50'])
    seen = dict.fromkeys(f for f in S.git(*args).stdout.splitlines() if f.strip() and not f.startswith(SKIP))
    return list(seen)[:NAMED]


def text(n: int, files: list[str]) -> str:
    """The pass's task text for `n` landed changes that touched `files`."""
    named = ', '.join(files) or 'none named'
    return (f'{app_user.TAG} Use the app as a person would after {n} landed changes: try what these files changed '
            f'({named}), plus one everyday task a person does with the app. Check: the report says what was tried, '
            'what was seen, and what was filed.')


def open_pass(ls: list[str]) -> bool:
    return any(l.lstrip().startswith('- [ ]') and app_user.tagged(l) for l in ls)


def queue(branch: str) -> str:
    """Queue a pass when due: `every` landed since the last one, none open. Its id, or ''."""
    cfg = settings()
    if not cfg or not MERGE.acquire(blocking=False):
        return ''
    hold = ExitStack()
    try:
        from agent_runner.status import read_events
        since, ids = since_last(read_events())
        if not ids or len(ids) < cfg['every']:
            return ''
        rel = S.plan_rel('TODO.md')
        if S.C.plan_external:
            hold.enter_context(plansync.locked(S.C))
            plansync.pull(S.C, force=True)
        elif S.git('branch', '--show-current').stdout.strip() != branch or \
                S.git('status', '--porcelain', '--', S.plan_rel('')).stdout.strip():
            return ''
        if open_pass(P.lines(S.ROOT / rel)):
            return ''
        why = f'{len(ids)} landed'
        tid = P.add(audit.kind(), text(len(ids), changed_files(branch, since)), todo=S.ROOT / rel, pri='normal')
        if not S.commit_plan(f'Plan: {tid}, app use ({why})', rel):
            S.git('checkout', '-q', '--', rel)
            return ''
        S.log(f'queued {tid} (app use: {why})', EV_APP_USE, tid, why=why)
        return tid
    finally:
        hold.close()
        MERGE.release()


def tick(run) -> str:
    """The end of a tick: queue a pass when one is due and `run` is idle. Its id, or ''."""
    if not settings() or not run.idle_said or time.time() - LOOKED[0] < audit.LOOK_EVERY:
        return ''
    LOOKED[0] = time.time()
    return queue(run.branch) if audit.idle(run) else ''
