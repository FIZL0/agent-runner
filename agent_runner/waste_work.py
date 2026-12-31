"""F910: the waste watcher, part 3: tests and tokens spent again on the same work.

Reads a run's run.log (with merge_health's parser) over the last day and works out:
- gates per landing and gate minutes per landing (a gate is a `the gate tests what changed`/`merged ahead` start,
  or a gate result line with no start seen);
- gates that failed on an entry ahead (`its gate failed on X, not yet passed`), split into those that failed at once
  (within FAST s of the failed-ahead line before it: the stack was being built, no test ran, R220's note; the first
  line of a storm counts as one that ran tests) and those that ran tests;
- gates restarted before they ended (a second start for the same entry with no result between);
- the same suite failing in three or more gates; tasks repaired or started three or more times;
- (from the sessions' transcripts) tokens of sessions whose task ended with no commit, and sessions whose context
  is resent at a large size.
F906: a merge in rapid mode runs no gate (`merge runs no test gate`): it counts as a landing with no gate.

Each finding has merge_health's shape ({'what', 'change', 'option', 'task', 'key', 'look'}), so merge_health.check
adds them to its report and its Needs you item: the option is a one-tap choice that queues a task. Nothing here
changes a setting.
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

from agent_runner.merge_health import LANDED, TID, WINDOW, _ids, parse

FAST = 3.0  # s: a failed-ahead line this soon after the one before failed before any test ran
GATE_START = re.compile(r': (the gate tests what changed since|merged ahead on the merge under test|'
                        r'the gate runs once more|gated alone on main ahead of the stack)')
AHEAD = re.compile(rf'^({TID}): its gate failed on ((?:{TID})(?:, {TID})*), not yet passed')
OWN_FAIL = re.compile(r': (its gate failed; out of the queue|the merge fails the gate)')
KILLED = re.compile(r': the gate had a process killed')
RAPID = re.compile(r': \[run\] merge_test is off \(rapid mode\)')
SUITE = re.compile(r'(tests/test_\w+\.py)(?::? FAIL| failed in the gate)')
REPAIR = re.compile(r'handing it to a repair session')
EMPTY_REPAIR = re.compile(r'the repair session committed nothing')
STARTS = re.compile(rf'^slot \d+: ({TID}) \(')
NO_COMMIT = re.compile(rf'^({TID}): no commits')
BIG_CONTEXT = 150_000  # tokens resent per turn: a session past this most of its turns is a chat grown too big
EXITED = re.compile(rf'^slot \d+: ({TID}) exited \(.*context \d+k first, (\d+)k peak\)')
BIG_PEAK_K = 100  # a session's context peak (run.log's exit line) past this many k tokens is resent at a large size


def stats(events: list[tuple[float, str]], now: float | None = None, window: float = WINDOW) -> dict:
    """The day's gate and repeat numbers of one run."""
    now = time.time() if now is None else now
    since = now - window
    s = {'landed': 0, 'rapid': 0, 'gates': 0, 'ahead': 0, 'ahead_fast': 0, 'ahead_ran': 0, 'own_fail': 0,
         'killed': 0, 'restarted': 0, 'empty_repairs': 0, 'deepest': 0, 'gate_minutes': 0.0}
    open_: dict[str, float] = {}
    suites: Counter = Counter()
    repairs: Counter = Counter()
    starts: Counter = Counter()
    no_commit: set[str] = set()
    landed: set[str] = set()
    last_ahead = 0.0
    for t, msg in events:
        if t < since or t > now:
            continue
        ids = _ids(msg)
        tid = ids[0] if ids else ''
        if m := EXITED.match(msg):
            if int(m[2]) >= BIG_PEAK_K:
                s.setdefault('big_context', []).append((m[1], int(m[2])))
            continue
        if m := STARTS.match(msg):
            starts[m[1]] += 1
            continue
        if m := NO_COMMIT.match(msg):
            no_commit.add(m[1])
        if RAPID.search(msg):
            s['rapid'] += 1
        if EMPTY_REPAIR.search(msg):
            s['empty_repairs'] += 1
        if tid and REPAIR.search(msg) and 'out of the queue' not in msg:  # one repair logs both lines
            repairs[tid] += 1
        for x in SUITE.findall(msg):
            suites[x] += 1
        if tid and GATE_START.search(msg):
            if tid in open_:
                s['restarted'] += 1
                s['gate_minutes'] += (t - open_[tid]) / 60
            open_[tid] = t
            s['gates'] += 1
            continue
        end = False
        if m := AHEAD.match(msg):
            s['ahead'] += 1
            s['deepest'] = max(s['deepest'], len(m[2].split(', ')) + 1)
            fast = t - last_ahead <= FAST
            s['ahead_fast' if fast else 'ahead_ran'] += 1
            last_ahead = t
            end = True
        elif tid and OWN_FAIL.search(msg) and 'its gate failed' in msg:
            s['own_fail'] += 1
            end = True
        elif tid and KILLED.search(msg):
            s['killed'] += 1
            end = True
        elif tid and LANDED.search(msg):
            if tid not in landed:  # one landing logs merged, landed on main and pushed: count it once
                landed.add(tid)
                s['landed'] += 1
            end = tid in open_
        if end and tid:
            if tid in open_:
                s['gate_minutes'] += (t - open_.pop(tid)) / 60
            elif not LANDED.search(msg):
                s['gates'] += 1  # a result with no start seen: one gate all the same
    gated = max(s['landed'] - s['rapid'], 0)
    s['gates_per_landing'] = s['gates'] / gated if gated else 0.0
    s['minutes_per_landing'] = s['gate_minutes'] / gated if gated else 0.0
    s['suites_failing'] = sorted(((n, c) for n, c in suites.items() if c >= 3), key=lambda x: -x[1])
    again = Counter(repairs)
    for k, c in starts.items():
        if c >= 3:
            again[k] = max(again[k], c - 1)
    s['tasks_again'] = sorted(((k, c) for k, c in again.items() if c >= 3), key=lambda x: -x[1])
    s['no_commit'] = sorted(no_commit)
    return s


# --- the sessions' tokens ------------------------------------------------------------------------------------------

TASK_IN = re.compile(rf'Your task is ({TID})')


def session(path: Path) -> dict:
    """One transcript: its task, tokens (in + out + cache), turns, and turns whose context is past BIG_CONTEXT."""
    rec = {'task': '', 'tokens': 0, 'turns': 0, 'big_turns': 0, 'peak': 0}
    try:
        lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return rec
    for ln in lines:
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        msg = d.get('message') if isinstance(d, dict) else None
        if not isinstance(msg, dict):
            continue
        if not rec['task'] and d.get('type') == 'user':
            c = msg.get('content')
            text = c if isinstance(c, str) else ' '.join(x.get('text', '') for x in c or [] if isinstance(x, dict))
            if m := TASK_IN.search(text):
                rec['task'] = m[1]
        u = msg.get('usage')
        if d.get('type') == 'assistant' and isinstance(u, dict):
            ctx = sum(int(u.get(k) or 0) for k in ('input_tokens', 'cache_read_input_tokens',
                                                    'cache_creation_input_tokens'))
            rec['tokens'] += ctx + int(u.get('output_tokens') or 0)
            rec['turns'] += 1
            rec['peak'] = max(rec['peak'], ctx)
            rec['big_turns'] += ctx >= BIG_CONTEXT
    return rec


def tokens(sessions: list[dict], no_commit: list[str]) -> dict:
    """Tokens of sessions whose task ended with no commit; sessions resent at a large size most turns."""
    lost = [x for x in sessions if x['task'] and x['task'] in set(no_commit)]
    big = [x for x in sessions if x['turns'] >= 10 and x['big_turns'] * 2 >= x['turns']]
    return {'lost_tokens': sum(x['tokens'] for x in lost), 'lost_sessions': len(lost),
            'big': sorted(big, key=lambda x: -x['tokens'])}


# --- findings, in merge_health's shape ------------------------------------------------------------------------------

def findings(name: str, s: dict, tok: dict | None = None) -> list[dict]:
    out = []

    def add(what: str, change: str, option: str, task: list[str], kind: str) -> None:
        key = f'ww:{name}:{kind}'
        look = ['R', f'Waste watcher [{key}]: {what}. Find the cause from the run log and fix it, or file the fix; '
                'never ask the person. The run drops this task when the finding clears.',
                '--files', 'plan/merge-health.md', '--pri', 'normal']
        out.append({'run': name, 'what': what, 'change': change, 'option': option, 'task': task, 'key': key,
                    'look': look})

    if s['ahead'] >= 30 and s['ahead'] > s['landed']:
        add(f'{name}: {s["ahead"]} gates failed on an entry ahead of them ({s["ahead_fast"]} at once, before any '
            f'test ran; {s["ahead_ran"]} after running tests) for {s["landed"]} landings; stacks up to '
            f'{s["deepest"]} deep', 'test fewer entries ahead: cap the stack depth at gates_max',
            f'Test fewer entries ahead on {name}',
            ['F', f'Waste watcher on {name}: cap the merge stack depth at [run] gates_max ({s["ahead"]} gates failed '
             f'on an entry ahead in a day, stacks {s["deepest"]} deep); log a gate that failed before any test ran '
             'apart from one that ran tests', '--files', 'agent_runner/merge_queue.py', '--pri', 'normal'],
            'stack')
    elif s['gates_per_landing'] > 2 and s['gates'] >= 10:
        add(f'{name}: {s["gates"]} gates for {s["landed"] - s["rapid"]} gated landings '
            f'({s["gates_per_landing"]:.1f} per landing, {s["minutes_per_landing"]:.0f} gate min each)',
            'queue a look at why gates repeat', f'Look into repeated gates on {name}',
            ['R', f'Waste watcher on {name}: {s["gates_per_landing"]:.1f} gates per landing in a day; find which '
             'gates repeat and why', '--files', 'plan/merge-health.md', '--pri', 'normal'], 'gates')
    for suite, c in s['suites_failing'][:2]:
        add(f'{name}: {suite} failed in {c} gates in a day', f'fix {suite} first',
            f'Fix {suite} first on {name}',
            ['T', f'Waste watcher on {name}: {suite} failed in {c} gates in a day; make it pass (or robust under '
             'load) before more merges pay for it', '--files', suite, '--pri', 'high'],
            f'suite:{suite}')
    if s['empty_repairs'] >= 3:
        add(f'{name}: {s["empty_repairs"]} repair sessions committed nothing', 'rerun a failed gate once before a '
            'repair session', f'Rerun a failed gate once on {name}',
            ['F', f'Waste watcher on {name}: rerun a failed gate once before starting a repair session '
             f'({s["empty_repairs"]} repairs committed nothing in a day)', '--files', 'agent_runner/merge_queue.py',
             '--pri', 'normal'], 'empty-repairs')
    for tid, c in s['tasks_again'][:3]:
        add(f'{name}: {tid} was repaired or started {c} times in a day', f'split or stop {tid}',
            f'Split or stop {tid} on {name}',
            ['R', f'Waste watcher on {name}: {tid} was repaired or started {c} times in a day; split it into smaller '
             'tasks or stop it, whichever its log shows', '--files', 'plan/merge-health.md', '--pri', 'normal'],
            f'again:{tid}')
    if tok and tok['lost_sessions'] >= 3:
        add(f'{name}: {tok["lost_sessions"]} sessions ended with no commit, {tok["lost_tokens"] / 1e6:.1f}M tokens',
            'queue a look at why sessions end with nothing', f'Look into sessions with no commit on {name}',
            ['R', f'Waste watcher on {name}: {tok["lost_sessions"]} sessions ({tok["lost_tokens"]:,} tokens) ended '
             'with no commit in a day; find the common cause', '--files', 'plan/merge-health.md', '--pri', 'normal'],
            'no-commit')
    if tok and tok['big']:
        b = tok['big'][0]
        add(f'{name}: {len(tok["big"])} session(s) resent over {BIG_CONTEXT // 1000}k tokens of context most turns '
            f'(e.g. {b["task"] or "a chat"}: peak {b["peak"] // 1000}k, {b["turns"]} turns)',
            'queue a look at what fills those contexts', f'Look into large contexts on {name}',
            ['R', f'Waste watcher on {name}: {len(tok["big"])} sessions resent over {BIG_CONTEXT:,} tokens most '
             'turns; find what fills them (agent-runner cost --files)', '--files', 'plan/merge-health.md',
             '--pri', 'normal'], 'big-context')
    big = s.get('big_context', [])
    if len(big) >= 3:
        worst = max(big, key=lambda x: x[1])
        add(f'{name}: {len(big)} sessions grew past {BIG_PEAK_K}k tokens of context, each turn resent '
            f'(worst {worst[0]}: {worst[1]}k)', 'queue a look at what fills those contexts',
            f'Look into large contexts on {name}',
            ['R', f'Waste watcher on {name}: {len(big)} sessions peaked past {BIG_PEAK_K}k tokens of context in a '
             f'day (worst {worst[0]} {worst[1]}k); find what fills them (agent-runner cost --files)', '--files',
             'plan/merge-health.md', '--pri', 'normal'], 'big-peak')
    return out


def records(path: Path, now: float | None = None, window: float = WINDOW, host: str | None = None) -> list[dict]:
    """F926: the gate record's lines (gate_pool's .runner/gates.jsonl) that ended in the window, of `host` when
    given; a broken line is skipped."""
    now = time.time() if now is None else now
    out = []
    try:
        lines = Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return []
    for ln in lines:
        try:
            r = json.loads(ln)
            end = float(r['end'])
        except (ValueError, KeyError, TypeError):
            continue
        if now - window <= end <= now and (host is None or r.get('host') in (None, host)):
            out.append(r)
    return out


def from_records(s: dict, recs: list[dict]) -> dict:
    """F926: true gate minutes from the gate record, in place of those guessed from run.log lines; also the gates
    that failed before any suite ran, and the deepest stack."""
    if not recs:
        return s
    s['gate_minutes'] = sum(float(r.get('minutes') or 0) for r in recs)
    s['gates'] = max(s['gates'], len(recs))
    s['no_tests'] = sum(1 for r in recs if r.get('no_tests'))
    s['deepest'] = max(s['deepest'], max(int(r.get('depth') or 0) for r in recs))
    s['minutes_from'] = 'record'
    gated = max(s['landed'] - s['rapid'], 0)
    s['gates_per_landing'] = s['gates'] / gated if gated else 0.0
    s['minutes_per_landing'] = s['gate_minutes'] / gated if gated else 0.0
    return s


def _own_record(name: str) -> Path | None:
    """F926: this machine's gate record, for a run log of this machine (merge_health names them 'x (host)')."""
    import socket
    try:
        from agent_runner import state
        p = Path(state.ROOT) / '.runner' / 'gates.jsonl'
    except Exception:  # noqa: BLE001
        return None
    if name != 'run.log' and not name.endswith(f'({socket.gethostname()})'):
        return None
    return p if p.exists() else None


def check(name: str, text: str, now: float | None = None, transcripts: list[Path] | None = None,
          record: Path | None = None) -> tuple[dict, list[dict]]:
    s = stats(parse(text), now)
    rec = record if record is not None else _own_record(name)
    if rec is not None:
        import socket
        from_records(s, records(rec, now, host=socket.gethostname() if record is None else None))
    tok = tokens([session(p) for p in transcripts], s['no_commit']) if transcripts else None
    if tok:
        s['tokens'] = tok
    return s, findings(name, s, tok)


def line(s: dict) -> str:
    return (f'landed {s["landed"]} (rapid {s["rapid"]}), gates {s["gates"]} ({s["gates_per_landing"]:.2f}/landing, '
            f'{s["gate_minutes"]:.0f} gate min, {s["minutes_per_landing"]:.1f}/landing), failed ahead {s["ahead"]} '
            f'(at once {s["ahead_fast"]}, ran tests {s["ahead_ran"]}, deepest {s["deepest"]}), own fails '
            f'{s["own_fail"]}, killed {s["killed"]}, restarted {s["restarted"]}, empty repairs {s["empty_repairs"]}, '
            f'suites failing 3+: {s["suites_failing"]}, tasks again 3+: {s["tasks_again"]}, no commit: '
            f'{len(s["no_commit"])}' + (f', failed before any test {s["no_tests"]} (gate record)'
                                         if 'no_tests' in s else ''))


def main(argv: list[str]) -> int:
    """`python3 -m agent_runner.waste_work RUN.LOG [--at ISO] [--tokens]`: print the day's numbers and findings."""
    import datetime as dt
    path = Path(argv[0]) if argv else Path('.runner/run.log')
    now = dt.datetime.fromisoformat(argv[argv.index('--at') + 1]).timestamp() if '--at' in argv else None
    paths = None
    if '--tokens' in argv:
        from agent_runner.cost import worker_transcripts
        paths = worker_transcripts(1 if now is None else max(1.0, (time.time() - now) / 86400 + 1))
    rec = path.parent / 'gates.jsonl'  # F926: the gate record beside the run log
    s, found = check(path.name, path.read_text(encoding='utf-8', errors='replace'), now, paths,
                     rec if rec.exists() else None)
    print(line(s))
    if 'tokens' in s:
        t = s['tokens']
        print(f'tokens: no-commit sessions {t["lost_sessions"]} ({t["lost_tokens"]:,}), big-context {len(t["big"])}')
    for f in found:
        print('OFF:', f['what'], '->', f['option'])
    return 0


if __name__ == '__main__':
    import sys
    raise SystemExit(main(sys.argv[1:]))
