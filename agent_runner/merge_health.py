"""F768: the merge health watcher.

Every `[run] health_every` (default 6h; '0' turns it off) the run reads the run.log of every agent-runner run on this
machine (*/.runner under ~/repos and ~) and on each ssh host in the hosts list (after a hosts scan there, so runs
added by nobody are found too), and works out over the last day how merges are doing: time from finished to landed
(median, worst), gates at once and their minutes, tests the picked gate missed (a test failing on main after its
merge), flakes, repairs, evictions, entries waiting over an hour, and a run that stopped with work waiting or crashed.

It writes one report page (published like a concept page, under the id `merge-health`) and, when something is off,
files a Needs you item: a research task blocked on a DECIDE whose options are the recommended changes, each stored
as option tasks so one tap queues it. Nothing off: no item. The machine-wide stamp keeps it to one check per period
whatever the number of runs on this machine.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import statistics
import time
from pathlib import Path
from typing import Callable

HOUR = 3600
WINDOW = 24 * HOUR
PAGE_ID = 'merge-health'
TAIL = 20000  # run.log lines read per run
LINE = re.compile(r'^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d) (.*)$')
TID = r'[A-Z]+\d+[A-Za-z0-9]*'
IDS = re.compile(rf'^((?:{TID})(?:, {TID})*):? ')

FINISHED = re.compile(rf'^(?:slot \d+: )?({TID}):? finished[;:]')
LANDED = re.compile(r': (merged, |landed on |merged anyway|pushed main -> )|^(?:[^:]*), (?:[A-Z]+\d+\w*) landed$')
RIDERS = re.compile(r': (?:merging together with|reusing the merge already built and gated[^)]*\) with) (.+?)(?: \(one gate run\))?$')
GATE_START = re.compile(r': (the gate tests what changed since|merged ahead on the merge under test)')
GATE_END = re.compile(r': (merged, |the gate on the merge built ahead (passed|failed)|.*fails the gate|not merged|'
                      r'the gate was stopped|the gate passed on the rerun|LEFT FOR A HUMAN|did not land|'
                      r'the gate failed on this exact merge|the gate already passed)')
GONE = re.compile(r': (not merged, parked as wip|LEFT FOR A HUMAN|did not land|no commits|dropped task/|'
                  r'.*: ticked$|research|docs only)|^(?:\S+ )?blocked:')
MISSED = re.compile(r'already fail without it|fails the gate the same way without it|missed by the picked|'
                    r'(full|whole) gate (fails|failed)')
FLAKE = re.compile(r'failed, then passed alone|the gate passed on the rerun|a flaky, runaway or failing test')
REPAIR = re.compile(r'handing it to a repair session|handing it back to the task|the repair session committed')
EVICT = re.compile(r'out of the queue for a repair|not merged, parked as wip|did not land')
STARTS = re.compile(rf'^slot \d+: ({TID}) \(')
LIFE = re.compile(r'^run (started|stopped|crashed)')
LIMIT_HOLD = re.compile(r'waits for the usage limits to reset')  # B1200: the merge queue is held by the limits


def parse(text: str) -> list[tuple[float, str]]:
    """(epoch, message) for each `=== <time> <message>` line; other lines (tracebacks) are left out."""
    out = []
    for ln in text.splitlines():
        if m := LINE.match(ln):
            try:
                out.append((dt.datetime.fromisoformat(m[1]).timestamp(), m[2]))
            except ValueError:
                continue
    return out


def _ids(msg: str) -> list[str]:
    m = IDS.match(msg)
    return m[1].split(', ') if m else []


def stats(events: list[tuple[float, str]], now: float | None = None, window: float = WINDOW) -> dict:
    """The numbers of one run over the last `window` seconds of its log."""
    now = time.time() if now is None else now
    since = now - window
    finished: dict[str, float] = {}
    riders: dict[str, list[str]] = {}
    waits: list[float] = []
    gates: dict[str, float] = {}
    spans: list[tuple[float, float]] = []
    s = {'missed': [], 'flakes': [], 'repairs': 0, 'evictions': 0, 'life': '', 'life_at': 0.0, 'life_line': ''}
    held = False  # B1200: the merge queue waits for the usage limits to reset: its entries are not stuck
    for t, msg in events:
        if LIMIT_HOLD.search(msg):
            held = True
            continue
        if held and (LIFE.match(msg) or LANDED.search(msg) or GATE_START.search(msg) or REPAIR.search(msg)
                     or GONE.search(msg)):
            held = False
        if m := LIFE.match(msg):
            s['life'], s['life_at'], s['life_line'] = m[1], t, msg
            if m[1] != 'started':
                for tid, t0 in gates.items():
                    spans.append((t0, t))
                gates.clear()
            continue
        ids = _ids(msg)
        if m := FINISHED.match(msg):
            finished.setdefault(m[1], t)
            continue
        if m := STARTS.match(msg):
            finished.pop(m[1], None)  # started again: not waiting to merge
            continue
        if m := RIDERS.search(msg):
            riders[ids[0] if ids else ''] = re.findall(TID, m[1])
        if ids and GATE_START.search(msg) and ids[0] not in gates:
            gates[ids[0]] = t
        elif ids and GATE_END.search(msg) and ids[0] in gates:
            spans.append((gates.pop(ids[0]), t))
        if t < since:
            if ids and (LANDED.search(msg) or GONE.search(msg)):
                for x in ids + riders.get(ids[0], []):
                    finished.pop(x, None)
            continue
        if MISSED.search(msg):
            s['missed'].append(msg)
        if FLAKE.search(msg):
            s['flakes'].append(msg)
        if REPAIR.search(msg):
            s['repairs'] += 1
        if 'caught before the merge queue' in msg:  # F856: done sent it back to its own session instead
            s['caught'] = s.get('caught', 0) + 1
        if EVICT.search(msg):
            s['evictions'] += 1
        if ids and LANDED.search(msg):
            for x in ids + riders.pop(ids[0], []):
                if x in finished:
                    waits.append(t - finished.pop(x))
        elif ids and GONE.search(msg):
            for x in ids:
                finished.pop(x, None)
    for t0 in gates.values():
        spans.append((t0, now))
    spans = [(a, b) for a, b in spans if b >= since]
    s['landed'] = len(waits)
    s['wait_median'] = statistics.median(waits) if waits else 0.0
    s['wait_worst'] = max(waits) if waits else 0.0
    s['gates'] = len(spans)
    s['gate_minutes'] = statistics.median([(b - a) / 60 for a, b in spans]) if spans else 0.0
    s['gate_worst'] = max([(b - a) / 60 for a, b in spans]) if spans else 0.0
    s['gates_at_once'] = _most_at_once(spans)
    s['waiting'] = sorted((tid, now - t) for tid, t in finished.items() if now - t > HOUR and t >= since and not held)
    s['events'] = sum(1 for t, _ in events if t >= since)
    return s


def _most_at_once(spans: list[tuple[float, float]]) -> int:
    pts = sorted([(a, 1) for a, _ in spans] + [(b, -1) for _, b in spans], key=lambda p: (p[0], p[1]))
    most = cur = 0
    for _, d in pts:
        cur += d
        most = max(most, cur)
    return most


def _mins(sec: float) -> str:
    m = int(sec // 60)
    return f'{m // 60} h {m % 60} min' if m >= 60 else f'{m} min'


SHORT_SECS = 15 * 60  # s held by memory or pressure in the window that makes a machine short (as vitals.slot_advice)


def short_of_memory(held: list[dict] | None) -> str:
    """F871b: why the machine was short of memory over the last hours (machine_budget.held() records), or ''."""
    held = held or []
    secs = sum(r.get('secs', 0) for r in held if r.get('kind') in ('memory', 'pressure'))
    kills = sum(1 for r in held if r.get('kind') == 'guard_kill')
    if kills:
        return f'{kills} session{"" if kills == 1 else "s"} stopped by the memory guard'
    if secs >= SHORT_SECS:
        return f'work held {secs / 60:.0f} min by memory or pressure'
    if any(r.get('kind') == 'swap' for r in held):
        return 'swap in use'
    return ''


def parse_held(text: str, now: float | None = None, window: float = 6 * 3600) -> list[dict]:
    """T276: machine_budget's held.jsonl text (as read from another machine) -> its records of the last window."""
    import time
    now = time.time() if now is None else now
    out = []
    for ln in text.splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict) and now - r.get('t', 0) <= window:
            out.append(r)
    return out


def remote_held(host: str, run, now: float | None = None) -> list[dict]:
    """T276: an ssh host's memory records (run(host, cmd) -> stdout); none when it keeps no held log or is down."""
    cmd = ('f="${XDG_CACHE_HOME:-$HOME/.cache}/agent-runner/machine-budget/held.jsonl"; '
           '[ -r "$f" ] && cat "$f"; true')  # F884: no POSIX-only path literal (test_windows_posix_scan)
    try:
        return parse_held(run(host, cmd) or '', now)
    except Exception:  # noqa: BLE001 - a host down gives no records, not a failed check
        return []


def findings(name: str, s: dict, held: list[dict] | None = None) -> list[dict]:
    """What is off in one run's numbers, each with a recommended change: {'what', 'change', 'option', 'task'},
    where 'task' is the plan add arguments its option queues (None: an option with no task, it only answers)."""
    out = []
    where = name

    def add(what: str, change: str, option: str, task: list[str] | None, kind: str = '') -> None:
        key = f'mh:{name}:{kind}'
        look = ['R', f'Merge health [{key}]: {what}. Find the cause from the run log and fix it, or file the fix; '
                'never ask the person. The run drops this task when the finding clears.',
                '--files', 'plan/merge-health.md', '--pri', 'normal']
        out.append({'run': name, 'what': what, 'change': change, 'option': option, 'task': task, 'key': key,
                    'look': look})

    if s['waiting']:
        ids = ', '.join(f'{t} ({_mins(w)})' for t, w in s['waiting'][:6])
        if s['life'] in ('stopped', 'crashed'):
            add(f'{where}: the run {s["life"]} with finished work waiting to merge: {ids}',
                f'start the run on {where} again', f'Start the run on {where} again', None, 'restart')
        else:
            add(f'{where}: finished work waits over an hour to land: {ids}',
                'queue a check of why these entries wait', f'Look into the wait on {where}',
                ['R', f'Merge health on {where}: {ids} waited over an hour after finishing without landing; find why '
                 'from its run.log and fix the cause or file it', '--files', 'agent_runner/merge_queue.py',
                 '--pri', 'normal'], 'waiting')
    if s['life'] == 'crashed':
        add(f'{where}: the run crashed ({s["life_line"][:120]})', 'queue a bug for the crash',
            f'Queue a fix for the crash on {where}',
            ['B', f'Merge health on {where}: the run crashed: {s["life_line"][:200]}; find the traceback in its '
             'run.log and fix it', '--files', 'agent_runner/loop.py', '--pri', 'high'], 'crash')
    slow = s['landed'] and (s['wait_median'] > 45 * 60 or s['wait_worst'] > 3 * HOUR)
    short = short_of_memory(held)
    if slow and short:
        add(f'{where}: merges are slow (median {_mins(s["wait_median"])}, worst {_mins(s["wait_worst"])}) and the '
            f'machine is short of memory ({short})',
            'lower [run] slots by one and keep gates_max as it is: more gates at once would need memory it lacks',
            f'Use one slot fewer on {where}',
            ['C', f'Merge health on {where}: lower [run] slots by one in its runner.toml (merges took median '
             f'{_mins(s["wait_median"])}, worst {_mins(s["wait_worst"])}, while the machine was short of memory: '
             f'{short}); do not raise gates_max', '--files', 'runner.toml', '--pri', 'normal'], 'slow-short')
    elif slow and s['gates_at_once'] <= 1:
        add(f'{where}: merges are slow (median {_mins(s["wait_median"])}, worst {_mins(s["wait_worst"])} from '
            f'finished to landed) with one gate at a time',
            'raise [run] gates_max to 3, so gates run side by side', f'Raise gates_max to 3 on {where}',
            ['C', f'Merge health on {where}: set [run] gates_max = 3 in its runner.toml (merges took median '
             f'{_mins(s["wait_median"])}, worst {_mins(s["wait_worst"])}, one gate at a time)', '--files',
             'runner.toml', '--pri', 'normal'], 'slow-gates1')
    elif slow:
        add(f'{where}: merges are slow (median {_mins(s["wait_median"])}, worst {_mins(s["wait_worst"])}) though '
            f'up to {s["gates_at_once"]} gates ran at once (median gate {s["gate_minutes"]:.0f} min)',
            'queue a look at what makes the gate slow', f'Look into the slow gate on {where}',
            ['R', f'Merge health on {where}: gates take median {s["gate_minutes"]:.0f} min, worst '
             f'{s["gate_worst"]:.0f} min; find the slowest suites and what to cut', '--files', 'tests/test_gate_time.py',
             '--pri', 'normal'], 'slow-gate')
    if s['missed']:
        add(f'{where}: {len(s["missed"])} time(s) a test failed after the picked tests let a merge through '
            f'(e.g. "{s["missed"][0][:120]}")', 'run the whole gate more often: [run] full_gate_every = 5',
            f'Run the whole gate every 5 merges on {where}',
            ['C', f'Merge health on {where}: set [run] full_gate_every = 5 in its runner.toml; the picked tests '
             f'missed {len(s["missed"])} failing test(s) in a day', '--files', 'runner.toml', '--pri', 'normal'], 'missed')
    if len(s['flakes']) >= 2:
        add(f'{where}: {len(s["flakes"])} flaky test runs in a day', 'queue a task to make the flaky tests robust',
            f'Fix the flaky tests on {where}',
            ['T', f'Merge health on {where}: {len(s["flakes"])} flaky test runs in a day ({s["flakes"][0][:150]}); '
             'make those tests robust against load', '--files', 'tests/_check.py', '--pri', 'normal'], 'flaky')
    if s['repairs'] + s['evictions'] >= 4:
        add(f'{where}: {s["repairs"]} repair(s) and {s["evictions"]} eviction(s) from the queue in a day',
            'queue a look at why so many merges fail the gate', f'Look into the failed merges on {where}',
            ['R', f'Merge health on {where}: {s["repairs"]} repairs and {s["evictions"]} evictions in a day; find '
             'the common cause in its run.log', '--files', 'agent_runner/merge_queue.py', '--pri', 'normal'], 'repairs')
    return out


# --- the report ---------------------------------------------------------------------------------------------------

def check(logs: dict[str, str], now: float | None = None,
          held: dict[str, list[dict]] | None = None) -> tuple[dict[str, dict], list[dict]]:
    """held: machine_budget.held() records per run name; by default this machine's for the runs here."""
    if held is None:
        import socket
        from agent_runner import machine_budget
        me = f'({socket.gethostname()})'
        mine = [n for n in logs if n.endswith(me)]
        recs = machine_budget.held(now=now) if mine else []
        held = {n: recs for n in mine}
    all_stats, found = {}, []
    for name, text in logs.items():
        s = stats(parse(text), now)
        if not s['events'] and s['life'] != 'crashed':
            continue  # a run idle all day: nothing to say
        all_stats[name] = s
        found += findings(name, s, held.get(name))
        from agent_runner import waste_work  # F910: tests spent again, on the same report and Needs you item
        s['waste'], more = waste_work.check(name, text, now)
        found += more
    return all_stats, found


def page(all_stats: dict[str, dict], found: list[dict], now: float | None = None) -> str:
    e = html.escape
    when = dt.datetime.fromtimestamp(time.time() if now is None else now).strftime('%Y-%m-%d %H:%M')
    rows = ''.join(
        f'<tr><td>{e(n)}</td><td>{s["landed"]}</td><td>{_mins(s["wait_median"])}</td><td>{_mins(s["wait_worst"])}</td>'
        f'<td>{s["gates"]}</td><td>{s["gates_at_once"]}</td><td>{s["gate_minutes"]:.0f} / {s["gate_worst"]:.0f}</td>'
        f'<td>{len(s["missed"])}</td><td>{len(s["flakes"])}</td><td>{s["repairs"]}{" (+%d caught at done)" % s["caught"] if s.get("caught") else ""}</td><td>{s["evictions"]}</td>'
        f'<td>{len(s["waiting"])}</td><td>{e(s["life"] or "-")}</td></tr>' for n, s in sorted(all_stats.items()))
    items = ''.join(f'<li><b>{e(f["what"])}</b><br>Recommended: {e(f["change"])}</li>' for f in found)
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>Merge health</title><style>body{font:15px system-ui;margin:1em}table{border-collapse:collapse;'
            'display:block;overflow-x:auto}td,th{border:1px solid #8884;padding:4px 6px;text-align:right}'
            'td:first-child,th:first-child{text-align:left}</style></head><body>'
            f'<h1>Merge health</h1><p>The last day of every run, checked {e(when)}.</p>'
            + (f'<h2>What is off</h2><ul>{items}</ul>' if found else '<p>Nothing is off.</p>')
            + '<h2>Runs</h2><table><tr><th>Run</th><th>Landed</th><th>Wait median</th><th>Wait worst</th><th>Gates</th>'
            '<th>At once</th><th>Gate min (median / worst)</th><th>Missed tests</th><th>Flakes</th><th>Repairs</th>'
            f'<th>Evictions</th><th>Waiting &gt;1h</th><th>Run</th></tr>{rows}</table></body></html>')


