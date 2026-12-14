"""F781 (issue #13): why a task tried this run stopped, what to do next, and `plan retry`.

A task the up run tried that is still open waits for its line to change before the run starts it again
(`land.retry_reopened`). Alone that reads as a stuck run, so each such task gets, from its last end event
(events.jsonl: parked, left, part landed, no commits):
- `why`: the failing step (clippy, build, tests, memory watch, merge conflict, session quit…) and the key line;
- `next`: the recommended next step;
- `log`: the log or gate file the line names, when it names one.
`plan retry ID [words]` notes the task with both, which changes its line, so the run starts it again in this
run and the next attempt's brief carries the note."""
from __future__ import annotations

import re

STEPS = (  # (the failing step, words in the reason that name it): the step named last in the reason wins
    ('memory watch', ('low on memory', 'memory watch', 'out of memory', 'oom')),
    ('clippy', ('clippy',)),
    ('merge conflict', ('conflict',)),
    ('build', ('build', 'compile', 'cargo check')),
    ('tests', ('test', 'failed (failures', 'failed (errors', 'assertionerror')),  # B1154: unittest's summary line
    ('session quit', ('session quit', 'session ended', 'stalled', 'quit')),
)
ENDS = ('parked', 'left', 'part landed', 'no commits')  # state.EV_PARKED, EV_LEFT, EV_PART, EV_NO_COMMITS
LOG = re.compile(r'(?:see|is in|in)\s+(/\S+?\.(?:log|txt|jsonl|md))\b|(/\S+\.log)\b')


def step_of(kind: str, why: str) -> str:
    """The failing step of an end event of `kind` with reason `why`, in a word or two."""
    if kind == 'part landed':
        return 'part done'
    if kind == 'no commits':
        return 'no commits'
    low = why.lower()
    at = {s: max((m.start() for w in words for m in re.finditer(rf'\b{re.escape(w)}(?:s|ed|ing)?\b' if w == 'quit' else rf'\b{re.escape(w)}', low)), default=-1)
          for s, words in STEPS}
    best = max(at, key=lambda s: at[s])  # the step named last: what still failed after any repair
    return best if at[best] >= 0 else 'merge' if kind == 'parked' else 'stopped'


def log_of(why: str) -> str:
    """The log or gate file `why` names, or ''."""
    m = LOG.search(why or '')
    return (m[1] or m[2]) if m else ''


def recommend(kind: str, step: str, wip: str = '') -> str:
    """The recommended next step for a task that ended as `kind` at `step` (its attempt kept on `wip`)."""
    if kind == 'part landed':
        return 'retry to finish the part that is left'
    if kind == 'left':
        return 'needs you: read why, then answer it under Needs you or retry'
    if kind == 'no commits':
        return 'retry with a note on what to do, or drop it if nothing is left to do'
    if step == 'memory watch':
        return 'retry once memory is free'
    if step == 'merge conflict':
        return f'retry from {wip} and resolve the conflict' if wip else 'retry and resolve the conflict'
    fix = {'clippy': 'fix the clippy warnings', 'build': 'fix the build', 'tests': 'fix the failing tests',
           'session quit': 'finish the work'}.get(step, 'fix what stopped it')
    return f'retry from {wip} and {fix}' if wip else f'retry and {fix}'


def stops(events: list[dict]) -> dict[str, dict]:
    """{task: its last end event} of `events` (oldest first)."""
    out = {}
    for e in events:
        if isinstance(e, dict) and e.get('kind') in ENDS and e.get('id'):
            out[str(e['id'])] = e
    return out


def about(e: dict | None) -> dict:
    """{'why', 'step', 'next', 'log'} of end event `e`; with none, what is said of a tried task with no record."""
    if not e:
        return {'why': 'stopped this run (no reason was recorded)', 'step': 'stopped', 'log': '',
                'next': 'retry it, or drop it'}
    kind = e.get('kind', '')
    why = ' '.join(str(e.get('why') or e.get('text') or '').split())
    if kind == 'part landed' and not e.get('why'):
        why = 'landed part done; the rest is still open'
    step = step_of(kind, why)
    line = why if len(why) <= 240 else why[:239] + '…'
    return {'why': f'{step}: {line}' if line and not line.lower().startswith(step) else line or step,
            'step': step, 'next': recommend(kind, step, str(e.get('wip') or '')), 'log': log_of(why)}


def read(c) -> list[dict]:
    """The end events in config `c`'s events.jsonl (a `plan` command has no run state loaded)."""
    import json
    try:
        text = c.notes('events.jsonl').read_text(encoding='utf-8', errors='replace')
    except (OSError, AttributeError):
        return []
    out = []
    for l in text.splitlines():
        try:
            e = json.loads(l)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get('kind') in ENDS:
            out.append(e)
    return out


def tried_rows(tids, events: list[dict] | None = None) -> dict[str, dict]:
    """{task: about(...)} for each of `tids`, from the run's events (read when not given)."""
    tids = [str(t) for t in tids or ()]
    if not tids:
        return {}
    if events is None:
        try:
            from agent_runner import status
            events = status.read_events()
            if not events:  # no run state loaded here: read the config's events.jsonl itself
                from agent_runner import state
                events = read(state.C) if state.C is not None else []
        except Exception:  # noqa: BLE001 - costs the words, not the caller
            events = []
    last = stops(events)
    return {t: about(last.get(t)) for t in tids}


def retry_note(info: dict, extra: str = '') -> str:
    """The note `plan retry` adds: why the last attempt stopped and what to do now."""
    note = f'retry: last attempt stopped at {info["why"]}; next: {info["next"]}'
    if info.get('log'):
        note += f' (log: {info["log"]})'
    return note + (f'; {extra.strip()}' if extra.strip() else '')


def forgive_parks(tid: str, c) -> list[str]:
    """B1153: a person's Retry is their go-ahead: the parked attempts of `tid` so far (wip/<ID>, wip/<ID>-N) are
    noted as seen in config `c`'s parked-seen.json, as `sched.forgive_park` does, so the PARK_LIMIT block does
    not stop it again at once. Returns the branches newly forgiven. A `plan` command has no run state loaded,
    so this reads the branches and the file itself."""
    import json
    import subprocess
    r = subprocess.run(['git', 'for-each-ref', '--format=%(refname:short)%09%(subject)', 'refs/heads/wip/'],
                       cwd=c.root, capture_output=True, text=True, encoding='utf-8', errors='replace')
    names = [n for l in r.stdout.splitlines() for n, _, s in [l.partition('\t')]
             if re.fullmatch(rf'wip/{re.escape(tid)}(?:-\d+)?', n) and not s.startswith(f'{tid} wip: uncommitted')]
    try:
        seen = json.loads(c.notes('parked-seen.json').read_text(encoding='utf-8'))
        seen = seen if isinstance(seen, dict) else {}
    except (OSError, ValueError):
        seen = {}
    got = [n for n in names if n not in seen.get(tid, ())]
    if got:
        seen[tid] = sorted(set(seen.get(tid, [])) | set(got))
        try:
            c.notes('parked-seen.json').write_text(json.dumps(seen, indent=1), encoding='utf-8')
        except OSError:
            return []
    return got


def lines(tids, events: list[dict] | None = None) -> list[str]:
    """`status`'s lines for the tasks tried this run: why each stopped, the next step and the retry command."""
    from agent_runner.state import C
    out = []
    for t, i in tried_rows(sorted(tids or ()), events).items():
        out.append(f'  {t}: {i["why"]}')
        out.append(f'      next: {i["next"]} - `{C.command} plan retry {t}`' + (f' (log: {i["log"]})' if i['log'] else ''))
    return out


def queue_words(st: dict, tids) -> dict[str, str]:
    """B1156: {task: 'in the merge queue (#N: its gate state)'} for those of `tids` that finished and wait in the
    merge queue (or merge now), which are not stopped."""
    from agent_runner.ui_model_mqueue import merge_queue_rows
    rows = {r['id']: r for r in merge_queue_rows(st)['rows']}
    merging = {str(t) for t in st.get('merging') or ()}
    out = {}
    for t in tids:
        if t in rows:
            out[t] = f"in the merge queue (#{rows[t]['place']}: {rows[t]['words']})"
        elif t in merging:
            out[t] = 'in the merge queue'
    return out


def status_block(st: dict, todo_lines: list[str]) -> str:
    """The `status` lines for tasks tried this run that are still open ('' when none)."""
    from agent_runner import plan as P
    try:
        tried = {str(t) for t in st.get('tried') or ()} & set(P.open_ids(todo_lines))
        queued = queue_words(st, tried)  # B1156: finished and in the merge queue, not stopped
        out = [f'  {t}: {queued[t]}' for t in sorted(queued)] + lines(tried - set(queued))
        return 'tried this run, still open:\n' + '\n'.join(out) if tried else ''
    except Exception as e:  # never let this hint break the rest of `status`
        return f'tried this run: could not read why ({e})'
