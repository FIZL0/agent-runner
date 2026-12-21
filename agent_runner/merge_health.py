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
    for t, msg in events:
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
    s['waiting'] = sorted((tid, now - t) for tid, t in finished.items() if now - t > HOUR and t >= since)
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


def findings(name: str, s: dict) -> list[dict]:
    """What is off in one run's numbers, each with a recommended change: {'what', 'change', 'option', 'task'},
    where 'task' is the plan add arguments its option queues (None: an option with no task, it only answers)."""
    out = []
    where = name

    def add(what: str, change: str, option: str, task: list[str] | None, kind: str = '') -> None:
        key = f'mh:{name}:{kind}'
        look = ['R', f'Merge health [{key}]: {what}. Find the cause from the run log and fix it, or file the fix; '
                'never ask the person. The run drops this task when the finding clears.',
                '--files', 'agent_runner/merge_health.py', '--pri', 'normal']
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
    if slow and s['gates_at_once'] <= 1:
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


# --- finding the runs ---------------------------------------------------------------------------------------------

def local_logs(home: Path | None = None) -> dict[str, Path]:
    home = home or Path.home()
    out = {}
    for pat in ('repos/*/.runner/run.log', '*/.runner/run.log'):
        for p in sorted(home.glob(pat)):
            out.setdefault(p.parent.parent.name, p)
    return out


def remote_logs(host: str, paths: list[str], run: Callable[[str, str], str]) -> dict[str, str]:
    """{project folder: the tail of its run.log} read over one ssh call."""
    if not paths:
        return {}
    script = '; '.join(f'echo "@@@ {p}"; tail -n {TAIL} "{p}/.runner/run.log" 2>/dev/null' for p in paths)
    out: dict[str, list[str]] = {}
    cur = None
    for ln in run(host, script).splitlines():
        if ln.startswith('@@@ '):
            cur = ln[4:].strip()
            out[cur] = []
        elif cur:
            out[cur].append(ln)
    return {k: '\n'.join(v) for k, v in out.items() if v}


def gather(run: Callable[[str, str], str] | None = None, log: Callable[[str], None] = print,
           home: Path | None = None) -> dict[str, str]:
    """{'<project> (<machine>)': run.log text} for every run here and on each known ssh host (scanned first)."""
    import socket
    from agent_runner import hosts, project_hosts as ph
    run = run or hosts.ssh_run
    out = {}
    me = socket.gethostname()
    for name, p in local_logs(home).items():
        try:
            out[f'{name} ({me})'] = '\n'.join(p.read_text(errors='replace').splitlines()[-TAIL:])
        except OSError as e:
            log(f'merge health: {p}: {e}')
    d = ph.load()
    for h in hosts.known_hosts(d):
        try:
            if added := hosts.scan(h, d, run):
                log(f'merge health: hosts scan {h} added {", ".join(added)}')
                ph.save(d)
            entries = {v['path']: (k, v.get('machine') or h) for k, v in d.items()
                       if v.get('ssh') == h and str(v.get('path', '')).startswith('/')}
            for path, text in remote_logs(h, list(entries), run).items():
                k, machine = entries[path]
                out[f'{k} ({machine})'] = text
        except Exception as e:  # noqa: BLE001 - one host down must not stop the others
            log(f'merge health: {h}: {e}')
    return out


# --- the report ---------------------------------------------------------------------------------------------------

def check(logs: dict[str, str], now: float | None = None) -> tuple[dict[str, dict], list[dict]]:
    all_stats, found = {}, []
    for name, text in logs.items():
        s = stats(parse(text), now)
        if not s['events'] and s['life'] != 'crashed':
            continue  # a run idle all day: nothing to say
        all_stats[name] = s
        found += findings(name, s)
    return all_stats, found


def page(all_stats: dict[str, dict], found: list[dict], now: float | None = None) -> str:
    e = html.escape
    when = dt.datetime.fromtimestamp(time.time() if now is None else now).strftime('%Y-%m-%d %H:%M')
    rows = ''.join(
        f'<tr><td>{e(n)}</td><td>{s["landed"]}</td><td>{_mins(s["wait_median"])}</td><td>{_mins(s["wait_worst"])}</td>'
        f'<td>{s["gates"]}</td><td>{s["gates_at_once"]}</td><td>{s["gate_minutes"]:.0f} / {s["gate_worst"]:.0f}</td>'
        f'<td>{len(s["missed"])}</td><td>{len(s["flakes"])}</td><td>{s["repairs"]}</td><td>{s["evictions"]}</td>'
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


def question(found: list[dict], link: str = '') -> str:
    runs = sorted({f['run'] for f in found})
    q = (f'DECIDE: Merge health found {len(found)} thing(s) off in {", ".join(runs[:3])}'
         f'{" and more" if len(runs) > 3 else ""}: which recommended change should be queued?')
    return q + ' [' + ' / '.join([f['option'] for f in found][:11] + ['Change nothing']) + ']' + (f' {link}' if link else '')


def file_item(found: list[dict], link: str, add=None, block=None, store=None) -> str:
    """File the Needs you item: a research task blocked on the DECIDE, its options stored as option tasks."""
    from agent_runner import option_tasks as ot, plan as P
    add = add or ot._plan_add
    real = block is None
    block = block or P.block
    store = store or ot.store
    tid = add(['R', 'Merge health: answer which recommended change to queue (the run filed this; its report '
               'lists what is off). Once answered, tick it: the chosen option queued its task.',
               '--files', 'plan/merge-health.md', '--pri', 'low', '--force'])
    if not tid:
        return ''
    q = question(found, link)
    store(q.removeprefix('DECIDE: ').rsplit(' [', 1)[0],
          {f['option']: [f['task']] if f['task'] else [] for f in found[:11]}, f'merge-health-{tid}')
    block(tid, q, after=[])
    if real:  # B1157: commit the block as plan add commits its line, or the main checkout holds every merge
        c = P.cfg()
        P._commit(c.root, [Path(c.todo), Path(c.done)], f'block {tid} (merge health)')
    return tid


# --- the tick -----------------------------------------------------------------------------------------------------

def every(v) -> float:
    """[run] health_every as seconds: '6h', '30m', '1d' or a number of hours; 0 turns it off."""
    s = str(v if v is not None else '6h').strip().lower()
    m = re.fullmatch(r'(\d+(?:\.\d+)?)\s*([dhm]?)', s)
    if not m:
        return 6 * HOUR
    return float(m[1]) * {'d': 86400, 'h': HOUR, 'm': 60, '': HOUR}[m[2]]


def due(stamp: Path, period: float, now: float) -> bool:
    if period <= 0:
        return False
    try:
        d = json.loads(stamp.read_text())
        last = d.get('at', 0)
        if d.get('pending'):  # C108a: a finding seen once is checked again soon
            period = min(period, PENDING_EVERY)
    except (OSError, ValueError, AttributeError):
        last = 0
    return now - last >= period


PENDING_EVERY = 30 * 60


def _plan_targets(home: Path | None = None) -> list[tuple[str, str]]:
    """Where the agent-runner plan is: [('', local root)] or [(ssh host, remote root)], local first."""
    from agent_runner import project_hosts as ph
    local = (home or Path.home()) / 'repos' / 'agent-runner'
    out = [('', str(local))] if (local / 'run').exists() else []
    for k, v in sorted(ph.load().items()):
        if k.lower() == 'agent-runner' and v.get('ssh') and str(v.get('path', '')).startswith('/'):
            out.append((v['ssh'], v['path']))
    return out


def queue_looks(found: list[dict], seen: list[str], log: Callable[[str], None] = print, run=None,
                home: Path | None = None) -> None:
    """C108a: queue the look of each finding whose key the last check saw too, unless an open look has the key."""
    import shlex
    import subprocess
    from agent_runner import hosts
    run = run or hosts.ssh_run
    todo = [f for f in found if f.get('key') in seen and f.get('look')]
    if not todo:
        return
    targets = _plan_targets(home)
    if not targets:
        log('merge health: no agent-runner project reachable; looks not queued')
        return

    def plan_text(t):
        try:
            if not t[0]:
                return (Path(t[1]) / 'plan' / 'TODO.md').read_text()
            return run(t[0], f'cat {shlex.quote(t[1] + "/plan/TODO.md")}')
        except Exception:  # noqa: BLE001
            return None
    texts = [plan_text(t) for t in targets]
    for f in todo:
        if any(x and re.search(rf'^- \[[ ~]\] .*\[{re.escape(f["key"])}\]', x, re.M) for x in texts):
            continue
        for t, x in zip(targets, texts):
            if x is None:
                continue
            try:
                if not t[0]:
                    r = subprocess.run([str(Path(t[1]) / 'run'), 'plan', 'add', *f['look']], cwd=t[1],
                                       capture_output=True, text=True, timeout=120)
                    if r.returncode:
                        raise RuntimeError(r.stderr.strip()[:200] or f'exit {r.returncode}')
                else:
                    run(t[0], f'cd {shlex.quote(t[1])} && ./run plan add ' + ' '.join(shlex.quote(a) for a in f['look']))
                log(f'merge health: queued a look for {f["key"]}')
                break
            except Exception as e:  # noqa: BLE001
                log(f'merge health: look for {f["key"]}: {e}')
        else:
            log(f'merge health: no agent-runner plan reachable for {f["key"]}')


def _busy(t: tuple[str, str], tid: str, run) -> bool:
    """A slot works on the task or a merge lands it (plan.run_on); unknown counts as busy."""
    import shlex
    try:
        if not t[0]:
            import sys
            sys.path.insert(0, t[1]) if t[1] not in sys.path else None
            from agent_runner import plan
            from agent_runner.config import Config
            return bool(plan.run_on(Config(Path(t[1])), tid))
        code = ('from agent_runner import plan; from agent_runner.config import Config; '
                f'print(plan.run_on(Config("{t[1]}"), "{tid}") or "-")')
        return run(t[0], f'cd {shlex.quote(t[1])} && python3 -c {shlex.quote(code)}').strip() != '-'
    except Exception:  # noqa: BLE001
        return True


def drop_cleared(found: list[dict], logs: dict[str, str], log: Callable[[str], None] = print, run=None,
                 home: Path | None = None, busy=None) -> None:
    """C108b: plan drop an open look whose finding is gone, when its run's log was read in this check;
    a look a slot works on or merges stays."""
    import shlex
    import subprocess
    from agent_runner import hosts
    run = run or hosts.ssh_run
    busy = busy or (lambda t, tid: _busy(t, tid, run))
    live = {f.get('key') for f in found}
    for t in _plan_targets(home):
        try:
            if not t[0]:
                text = (Path(t[1]) / 'plan' / 'TODO.md').read_text()
            else:
                text = run(t[0], f'cat {shlex.quote(t[1] + "/plan/TODO.md")}')
        except Exception:  # noqa: BLE001
            continue
        for m in re.finditer(r'^- \[[ ~]\] \*\*([A-Z]+\d+[a-z0-9]*)\*\*.*?\[(mh:(.+):[a-z]+)\]', text or '', re.M):
            tid, key, name = m[1], m[2], m[3]
            if name not in logs or key in live or busy(t, tid):
                continue
            why = f'the finding cleared ({key})'
            try:
                if not t[0]:
                    r = subprocess.run([str(Path(t[1]) / 'run'), 'plan', 'drop', tid, why], cwd=t[1],
                                       capture_output=True, text=True, timeout=120)
                    if r.returncode:
                        raise RuntimeError(r.stderr.strip()[:200] or f'exit {r.returncode}')
                else:
                    run(t[0], f'cd {shlex.quote(t[1])} && ./run plan drop {tid} {shlex.quote(why)}')
                log(f'merge health: dropped {tid}, {why}')
            except Exception as e:  # noqa: BLE001
                log(f'merge health: drop {tid}: {e}')


def run_check(stamp: Path, log: Callable[[str], None] = print, logs: dict[str, str] | None = None,
              publish=None, file=file_item, now: float | None = None, run=None, home: Path | None = None) -> dict:
    """One check: report page, and a Needs you item when something is off; never raises."""
    now = time.time() if now is None else now
    try:
        prev = json.loads(stamp.read_text())
    except (OSError, ValueError):
        prev = {}
    rec = {'at': now, 'item': prev.get('item', '')}
    try:
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps(rec))
        logs = gather(log=log) if logs is None else logs
        all_stats, found = check(logs, now)
        src = stamp.with_name('merge-health.html')
        src.write_text(page(all_stats, found, now), encoding='utf-8')
        if publish is None:
            from agent_runner import page_copy
            publish = page_copy.publish_page
        _, link = publish(PAGE_ID, src)
        rec.update(runs=len(all_stats), found=len(found), page=link or str(src))
        old = prev.get('seen', [])
        keys = [f['key'] for f in found if f.get('key')]
        rec['seen'] = keys
        rec['pending'] = [k for k in keys if k not in old]
        queue_looks(found, old, log, run, home)
        drop_cleared(found, logs, log, run, home)
        if found and not _open(prev.get('item', '')):
            rec['item'] = (open_item() if file is file_item else '') or file(found, link) or ''
        log(f'merge health: {len(all_stats)} run(s) checked, {len(found)} thing(s) off'
            + (f'; asked under Needs you ({rec["item"]})' if found and rec['item'] else '') + f'; report {link or src}')
        stamp.write_text(json.dumps(rec))
    except Exception as e:  # noqa: BLE001
        log(f'merge health: {e}')
    return rec


def _open(tid: str) -> bool:
    """The item filed last time still waits for an answer: no second one."""
    if not tid:
        return False
    try:
        from agent_runner.state import C
        text = (Path(C.root) / 'plan' / 'TODO.md').read_text()
    except Exception:  # noqa: BLE001
        return False
    return bool(re.search(rf'^- \[[ ~]\] \*\*{re.escape(tid)}\*\*', text, re.M))


def open_item(text: str | None = None) -> str:
    """T103: the id of a Merge health item still open in the plan ('' when none). A stamp that lost its item (another
    config dir filed it, or the stamp was rewritten) adopts it, so no second item is tried: `plan add` refuses the
    word-for-word twin, and the check then said nothing about it."""
    try:
        if text is None:
            from agent_runner.state import C
            text = (Path(C.root) / 'plan' / 'TODO.md').read_text()
    except Exception:  # noqa: BLE001
        return ''
    m = re.search(r'^- \[[ ~]\] \*\*([A-Z]+\d+\w*)\*\*.*? Merge health: answer which recommended change', text, re.M)
    return m[1] if m else ''


AT = [0.0]


def tick(log: Callable[[str], None] = print) -> None:
    """From the run loop: at most once a minute look at the stamp; a due check runs in a thread."""
    if time.time() - AT[0] < 60:
        return
    AT[0] = time.time()
    try:
        from agent_runner.home import config_dir
        from agent_runner.state import C
        period = every(C.run.get('health_every', '6h'))
        stamp = config_dir() / 'merge_health.json'
        if not due(stamp, period, time.time()):
            return
    except Exception as e:  # noqa: BLE001
        log(f'merge health: {e}')
        return
    import threading
    threading.Thread(target=run_check, args=(stamp, log), daemon=True).start()


def main(argv: list[str]) -> int:
    """`python3 -m agent_runner.merge_health [--dry]`: one check now (--dry: print the findings, file nothing)."""
    if '--dry' in argv:
        all_stats, found = check(gather())
        out = Path(argv[argv.index('--dry') + 1]) if len(argv) > argv.index('--dry') + 1 else None
        if out:
            out.write_text(page(all_stats, found), encoding='utf-8')
            print('report written to', out)
        for n, s in sorted(all_stats.items()):
            print(f'{n}: landed {s["landed"]}, wait median {_mins(s["wait_median"])} worst {_mins(s["wait_worst"])}, '
                  f'gates {s["gates"]} (at once {s["gates_at_once"]}), missed {len(s["missed"])}, flakes '
                  f'{len(s["flakes"])}, repairs {s["repairs"]}, evictions {s["evictions"]}, waiting {len(s["waiting"])}, '
                  f'run {s["life"] or "-"}')
        for f in found:
            print('OFF:', f['what'], '->', f['change'])
        return 0
    from agent_runner.home import config_dir
    from agent_runner.state import init
    init()
    print(json.dumps(run_check(config_dir() / 'merge_health.json')))
    return 0


if __name__ == '__main__':
    import sys
    raise SystemExit(main(sys.argv[1:]))
