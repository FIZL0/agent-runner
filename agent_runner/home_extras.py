"""F699: All projects' extras: the account's weekly usage with 'Pause all at 90%', pinned projects, and what
landed or failed today across all projects.

Kept in the registry (home.json): 'pinned' (project keys shown on top), 'pause_all_at' (bool: pause every run
once the week's usage reaches PAUSE_AT) and 'paused_week' (the week's reset time it last paused for, so a run
resumed by hand that week is not paused again)."""

from __future__ import annotations

import json
import threading
from pathlib import Path

PAUSE_AT = 90  # % of the account's 7-day usage at which 'Pause all at 90%' pauses every run
TODAY_MAX = 50  # landed or failed tasks listed per project and day
FAILED = ('parked', 'no commits', 'left')  # state.EV_PARKED, EV_NO_COMMITS, EV_LEFT: a task that ended without landing


def week_usage(known=None) -> dict | None:
    """{'pct': the account's 7-day usage %, 'resets': when its week resets ('' unknown)} from the last kept
    reading (no fetch), None when there is none."""
    if known is None:
        from agent_runner.watch import known_usage
        known = known_usage
    try:
        w = (known() or {}).get('seven_day')
    except Exception:  # noqa: BLE001 - a usage reading never breaks the page
        return None
    if not isinstance(w, dict) or not isinstance(w.get('utilization'), (int, float)):
        return None
    return {'pct': round(w['utilization']), 'resets': str(w.get('resets_at') or '')}


def pause_due(rows: list[dict], use: dict | None, reg: dict) -> list[dict]:
    """The rows 'Pause all at 90%' pauses now: every run up and not paused, when the switch is on, the week is at
    PAUSE_AT or past, and this week was not paused for already."""
    if not week_due(use, reg):
        return []
    return [r for r in rows if (r.get('state') or 'off') != 'off' and not r.get('paused')]


def week_due(use: dict | None, reg: dict) -> bool:
    """The switch is on, the week is at PAUSE_AT or past, and this week was not paused for yet."""
    return bool(reg.get('pause_all_at') and use and use['pct'] >= PAUSE_AT and reg.get('paused_week') != use['resets'])


_PAUSING = threading.Lock()


def pause_all_check(rows: list[dict], use: dict | None, act, load, save) -> None:
    """Pause the runs `pause_due` names, in the background (`act(root, 'pause')`), and keep the week paused for."""
    if not week_due(use, load()):
        return

    def go():
        with _PAUSING:
            reg = load()
            if not week_due(use, reg):
                return
            due, ok = pause_due(rows, use, reg), True
            for r in due:
                try:
                    ok = bool((act(Path(r['root']), 'pause') or {}).get('ok')) and ok
                except Exception:  # noqa: BLE001 - one run's failure leaves the others paused
                    ok = False
            if ok:  # a failed pause is tried again on the next look; the paused runs are not in `due` then
                reg['paused_week'] = use['resets']
                save(reg)
    threading.Thread(target=go, name='home-pause-all', daemon=True).start()


def today_said(events: Path, day: str, names: dict | None = None) -> dict:
    """{'landed': [{'id', 'title'}], 'failed': [{'id', 'title', 'why'}]} of `day` (YYYY-MM-DD) from a project's
    event log, newest first; a task that failed and then landed counts as landed."""
    tail_bytes = 512 * 1024  # as ui_model_snapshot.FACTS_TAIL: more than a day of events
    names = names or {}
    try:
        with open(events, 'rb') as f:
            f.seek(max(0, events.stat().st_size - tail_bytes))
            tail = f.read().decode('utf-8', 'replace').splitlines()
    except OSError:
        return {'landed': [], 'failed': []}
    landed, failed, seen = [], [], set()
    for line in reversed(tail):
        if f'"{day}T' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict) or not isinstance(e.get('id'), str) or e['id'] in seen:
            continue
        k, tid = e.get('kind'), e['id']
        if k in ('landed', 'part landed'):
            seen.add(tid)
            landed.append({'id': tid, 'title': names.get(tid, tid)})
        elif k in FAILED:
            seen.add(tid)
            failed.append({'id': tid, 'title': names.get(tid, tid), 'why': str(e.get('why') or k)[:200]})
    return {'landed': landed[:TODAY_MAX], 'failed': failed[:TODAY_MAX]}


_TODAY: dict[str, tuple] = {}  # project root -> (marks of the files read, its today_said): kept until one changes


def project_today(root: Path) -> dict:
    """`today_said` of the project at `root`, today; empty lists when its plan cannot be read."""
    import datetime as dt
    try:
        from agent_runner import plan_concepts
        from agent_runner import plan as P
        from agent_runner.config import Config
        c = Config(root)
        files = (c.notes('events.jsonl'), c.todo, c.done)
        marks = [dt.date.today().isoformat()]
        for f in files:
            try:
                s = f.stat()
                marks.append((s.st_size, s.st_mtime_ns))
            except OSError:
                marks.append(None)
        if (hit := _TODAY.get(str(root))) and hit[0] == marks:
            return hit[1]
        out = today_said(files[0], marks[0], plan_concepts.titles(c.done, c.todo, width=200))
        _TODAY[str(root)] = (marks, out)
        return out
    except (OSError, SystemExit, ValueError, KeyError, TypeError):
        return {'landed': [], 'failed': []}


def set_pin(reg: dict, key: str, on: bool) -> dict:
    """The registry with project `key` pinned (on) or not."""
    pins = [k for k in reg.get('pinned') or [] if k != key]
    reg['pinned'] = pins + [key] if on else pins
    return reg


# --- F700: All projects' extras 6-8: '+ Task' (Home's 'task' action), 'Release ready', a project's Needs you snoozed

SNOOZE_FOR = 24 * 3600  # s a snoozed project's Needs you stays off All projects
TASK_KINDS = 'FBDCTR'  # the kinds '+ Task' offers: feature, bug, docs, cleanup, tests, research


def set_snooze(reg: dict, key: str, on: bool, now: float) -> dict:
    """The registry with project `key`'s Needs you snoozed for a day from `now` (on), or woken; ones past due go."""
    keep = {k: t for k, t in (reg.get('snoozed') or {}).items() if k != key and t > now}
    reg['snoozed'] = {**keep, key: now + SNOOZE_FOR} if on else keep
    return reg


def snoozed_now(reg: dict, now: float) -> dict:
    """{project key: until (epoch s)} of the snoozes still on at `now`."""
    return {k: t for k, t in (reg.get('snoozed') or {}).items() if t > now}


def release_ready(queue: list[dict]) -> str:
    """The release (V) task ready to start in a project whose open tasks are `queue`, in plan order: it waits for
    everything ahead of it, so it is ready when it is the first open task; '' for none."""
    first = (queue or [{}])[0].get('id') or ''
    return first if first.startswith('V') else ''
