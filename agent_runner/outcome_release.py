"""B942: a release (V) task's post-merge check is the runner's, not a skipped check. Split out of outcome.py (C101);
outcome re-exports these names."""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path

RELEASE_WAIT = 2 * 3600  # how long after the release task lands the release may take to show up
_RELEASE_CHECK = re.compile(r'release (workflow|view)|gh release|release tag|the release$', re.I)


def is_release(tid: str) -> bool:
    return bool(re.match(r'V\d', tid or ''))


def _pending_file(c, tid: str) -> Path:
    return c.notes('outcome-release', f'{tid}.json')


def split_release_checks(tid: str, o: dict) -> tuple[dict, list[str]]:
    """A V task's skipped checks about the release itself (workflow, tag, gh release view) come out of `o`: the runner
    checks them after the merge. Returns (the outcome left, the release checks taken out)."""
    if not is_release(tid):
        return o, []
    rel = [ch for ch in o.get('checks') or [] if ch and _RELEASE_CHECK.search(ch)]
    if not rel:
        return o, []
    left = [ch for ch in o['checks'] if ch not in rel]
    res = o['result'] if o['result'] != 'check skipped' or left else 'fixed'
    return {**o, 'checks': left, 'result': res}, rel


def _gh_run(args: list[str], cwd=None) -> tuple[int, str, str]:
    import subprocess
    try:
        p = subprocess.run(['gh', *args], capture_output=True, text=True, timeout=60, cwd=cwd)
        return p.returncode, p.stdout, p.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return 1, '', str(e)


def _gh(args: list[str], cwd=None) -> str:
    rc, out, _ = _gh_run(args, cwd)
    return out if rc == 0 else ''


_NO_REPO = re.compile(r'Could not resolve to a Repository|HTTP 404|not a git repository|no git remotes', re.I)


def release_cmd(cmd: str, since: float, cwd=None) -> tuple[str, str]:
    """B1240: `[run] release_check`: exit 0 released, 75 not yet, other failed (its output the log)."""
    import subprocess
    try:
        p = subprocess.run(cmd.replace('{since}', str(int(since))), shell=True, capture_output=True, text=True,
                           timeout=300, cwd=cwd)
    except (OSError, subprocess.SubprocessError) as e:
        return 'failed', f'release_check failed:\n{e}'
    if p.returncode == 0:
        return 'ok', ''
    if p.returncode == 75:
        return 'pending', ''
    return 'failed', f'release_check exited {p.returncode}:\n' + (p.stdout + p.stderr)[-4000:]


def _ts(s: str) -> float:
    try:
        return dt.datetime.fromisoformat((s or '').replace('Z', '+00:00')).timestamp()
    except ValueError:
        return 0.0


def gh_release(since: float, cwd=None) -> tuple[str, str]:
    """('ok', '') when a GitHub release was published since `since`; ('failed', <log>) when a workflow run started
    since then failed; ('none', <why>) when there is no GitHub repo gh can see, or it has no release and no workflow
    run (B1240); else ('pending', '')."""
    rc, out, err = _gh_run(['release', 'view', '--json', 'publishedAt'], cwd)
    if rc != 0 and _NO_REPO.search(err or ''):
        return 'none', f'no GitHub repo gh can see: {(err or "").strip()[:200]}'
    if rc != 0 and re.search(r'release not found', err or '', re.I) \
            and _gh(['run', 'list', '--limit', '1', '--json', 'databaseId'], cwd).strip() in ('', '[]'):
        return 'none', 'the GitHub repo has no release and no workflow run'
    try:
        rel = json.loads(out if rc == 0 else '{}')
    except ValueError:
        rel = {}
    if _ts(rel.get('publishedAt', '')) >= since - 300:
        return 'ok', ''
    try:
        runs = json.loads(_gh(['run', 'list', '--limit', '10', '--json', 'databaseId,conclusion,createdAt,name'], cwd)
                          or '[]')
    except ValueError:
        runs = []
    for r in runs:
        if _ts(r.get('createdAt', '')) >= since - 300 and r.get('conclusion') in ('failure', 'startup_failure') \
                and re.search(r'release|publish', r.get('name') or '', re.I):
            log = _gh(['run', 'view', str(r.get('databaseId')), '--log-failed'], cwd)
            return 'failed', f'{r.get("name", "workflow")} failed:\n' + log[-4000:]
    return 'pending', ''


def release_fix_text(tid: str, title: str, log: str) -> str:
    rest = [l.strip() for l in (log or '').splitlines()[1:] if l.strip()]
    first = next((l for l in rest if 'error' in l.lower()), rest[-1] if rest else '')
    why = (log or '').splitlines()[0] if log else 'no release appeared after the merge'
    return (f'Fix the release of {title} ({tid}): {why}' + (f' ({first[:200]})' if first else '')
            + '. Read the workflow\'s failure log (gh run view --log-failed), fix it and publish the release.')


def check_releases(c, now: float | None = None, released=gh_release, add=None) -> list[str]:
    """B942, after a V task lands: a release that exists clears its pending check, nothing filed; a failed release
    workflow, or no release after RELEASE_WAIT, queues a B task to fix it with the failure log. Returns the ids queued."""
    now = time.time() if now is None else now
    if add is None:
        from agent_runner.option_tasks import _plan_add as add
    try:
        files = sorted(c.notes('outcome-release', 'x').parent.glob('*.json'))
        if not files:
            return []
        from agent_runner.ready import _ticked
        done = _ticked(c)
    except (OSError, SystemExit, AttributeError):
        return []
    if released is gh_release:
        cmd = str((getattr(c, 'run', None) or {}).get('release_check') or '')
        try:
            from agent_runner.config import main_checkout
            cwd = main_checkout(c.root)
        except (Exception, SystemExit):  # noqa: BLE001
            cwd = None
        released = (lambda s: release_cmd(cmd, s, cwd)) if cmd else (lambda s: gh_release(s, cwd))
    filed = []
    for f in files:
        tid = f.stem
        if tid not in done:
            continue
        try:
            r = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            f.unlink(missing_ok=True)
            continue
        landed = r.setdefault('landed', now)
        state, log = released(r.get('at') or landed)
        if state in ('ok', 'none'):
            if state == 'none':
                try:
                    from agent_runner.state import log as _log
                    _log(f'{tid}: post-release check skipped, nothing filed: {log}', tid=tid)
                except Exception:  # noqa: BLE001
                    pass
            f.unlink(missing_ok=True)
            continue
        if state != 'failed' and now - landed < RELEASE_WAIT:
            f.write_text(json.dumps(r), encoding='utf-8')
            continue
        text = release_fix_text(tid, r.get('title') or tid, log)
        if log:
            log_file = c.notes('outcome-release', f'{tid}.log')
            log_file.write_text(log, encoding='utf-8')
            text += f' Log: {log_file}'
        new = add(['B', text, '--pri', 'high', '--force'])
        f.unlink(missing_ok=True)
        filed.append(new or tid)
    return filed


def pend_release(c, tid: str, title: str = '') -> Path:
    """`done` of a V task: the runner checks its release once it lands (`check_releases`)."""
    f = _pending_file(c, tid)
    f.write_text(json.dumps({'at': time.time(), 'title': title or tid}), encoding='utf-8')
    return f


RELEASE_EVERY = 300


def release_tick(c) -> None:
    """Needs you's listing runs `check_releases` at most every RELEASE_EVERY seconds, and only with a release pending."""
    try:
        d = c.notes('outcome-release', 'x').parent
        if not any(d.glob('*.json')):
            return
        stamp = d / '.checked'
        if stamp.exists() and time.time() - stamp.stat().st_mtime < RELEASE_EVERY:
            return
        stamp.touch()
        check_releases(c)
    except Exception:  # noqa: BLE001 - a release check never breaks the listing
        pass
