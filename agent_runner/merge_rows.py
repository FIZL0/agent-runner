"""F426e: the tasks that merge now, for the run page's Status: each with its step, the run log's last words on it, and
its session's link. A task's slot may be on its next task by then, so the slots' rows do not have them."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from agent_runner import state as S

TAIL = 65536  # bytes of the run log looked through for the steps
LINE = re.compile(r'=== \S+ (.*)')
RIDES = re.compile(r'(\S+): merging together with (.+?) \(')
REUSES = re.compile(r'(\S+): reusing the merge already built and gated .*? with (.+)$')  # T98: a batch led anew
ENDS = re.compile(r'(\S+): (?:the batch fails the gate; \S+ again alone|merged, ticked)')  # T98: that lead's batch is over


def rides(line: str, ended: set[str]) -> tuple[str, list[str]] | None:
    """T98: (lead, riders) when `line` starts a batch that has not ended since; `ended` gathers, scanning the log
    backwards, the leads whose batch was split or landed later."""
    if m := ENDS.match(line):
        ended.add(m[1])
        return None
    m = RIDES.match(line) or REUSES.match(line)
    return None if not m or m[1] in ended else (m[1], m[2].split(', '))
TESTING, WAITS, UNKNOWN = 'Testing the merge', 'Waiting to merge', 'Not merged yet'  # B831: no step logged yet
LINKS: dict[str, str] = {}  # {task: its session's link}, while it merges: reading one goes through every slot log
MISSED: dict[str, float] = {}  # B1352: {task: when its link was last looked for and not found}
LOOK_AGAIN = 60.0  # s before a link not found is looked for again


def log_lines() -> list[str]:
    """The run log's last lines, without their time."""
    try:
        with open(S.C.notes('run.log'), 'rb') as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - TAIL))
            text = f.read().decode('utf-8', 'replace')
    except OSError:
        return []
    return [m[1] for line in text.splitlines() if (m := LINE.match(line))]


def step(tid: str, lines: list[str]) -> str:
    """What the run log last said of the merge of `tid`, in words for the page; '' when it has said nothing since the
    task last left its slot."""
    ended: set[str] = set()
    for line in reversed(lines):
        if re.match(rf'slot \S+: {re.escape(tid)}(?![\w-])', line):
            return ''
        if b := rides(line, ended):  # a batch: the log names the task that leads it
            if tid in b[1]:
                return f'Merging together with {b[0]} (one gate run)'
        if line.startswith(tid + ': '):
            said = re.sub(r'\s+[—–]\s+', ', ', line[len(tid) + 2:]).strip()
            return said[:1].upper() + said[1:]
    return ''


AFTER = re.compile(r'(\S+): (?:finished; it lands after (.+?), on whose merge|waits for (.+?) to merge first)')  # T98: or on a conflict


def batch_of(tid: str, lines: list[str]) -> tuple[str, list[str]]:
    """F766: the merge `tid` rides in now and the tasks it waits on: (the batch's leading task or '', the ids its own
    merge waits for), from the run log since `tid` last left its slot."""
    lead, after, ended = '', [], set()
    for line in reversed(lines):
        if re.match(rf'slot \S+: {re.escape(tid)}(?![\w-])', line):
            break
        b = rides(line, ended)
        if not lead and b and (b[0] == tid or tid in b[1]):
            lead = b[0]
        if not after and (m := AFTER.match(line)) and m[1] == tid:
            after = (m[2] or m[3]).split(', ')
    return lead, after


def live_gates() -> list[dict]:
    """The merge gates running now, and the fix or repair session (`kind`), from their records. Never `merge.gate_runs`, which removes a record it cannot
    read: here it may be one the run is just writing."""
    from agent_runner.merge import GATES, gate_alive
    out = []
    for f in [*S.C.notes(GATES).glob('*.json'), S.C.notes('master.json')]:
        try:
            s = json.loads(f.read_text(encoding='utf-8'))
            if gate_alive(s):
                out.append(s)
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    return out + slot_gates()  # B852: the slots' own gates too, marked `slot_gate`


def stage(tid: str, gates: list[dict]) -> str:
    """Where the merge of `tid` is when the run log has no step of it: a running gate holds it, or what runs in the merge
    worktree (one merge at a time) is another task's, so it waits. With neither the run cannot tell."""
    gates = [s for s in gates if not s.get('slot_gate')]
    mine = [s for s in gates if tid in (s.get('tids') or [s.get('tid')])]
    if mine:
        return UNKNOWN if all(s.get('kind') for s in mine) else TESTING
    return WAITS if any(Path(s.get('cwd') or '').name == 'merge' for s in gates) else UNKNOWN


def link_of(tid: str, bridge) -> str:
    """Its last session's claude.ai link, '' for none."""
    if tid not in LINKS and time.monotonic() - MISSED.get(tid, -LOOK_AGAIN) >= LOOK_AGAIN:
        try:
            from agent_runner.watch import last_session
            last = last_session(tid)
            if link := bridge(last[1]) if last else '':
                LINKS[tid] = link
            else:
                MISSED[tid] = time.monotonic()  # B1352: no link yet: not every snapshot goes through the slot logs again
        except Exception:  # noqa: BLE001 - costs the link, not the snapshot
            pass
    return LINKS.get(tid, '')


def rows(st: dict, titles: dict[str, str], bridge, links=None) -> list[dict]:
    """The merging tasks of STATE `st`: id, title, step, link. `bridge`: a session's link from its id; `links` given
    (as `ui_model.session_rows`): no link is looked up."""
    ids = list(st.get('merging') or [])
    for t in set(LINKS) - set(ids):
        LINKS.pop(t, None)
    for t in set(MISSED) - set(ids):
        MISSED.pop(t, None)
    lines = log_lines() if ids else []
    gates = live_gates() if ids else []
    out = []
    for t in ids:
        lead, after = batch_of(t, lines)
        out.append({'id': t, 'title': titles.get(t, ''), 'step': step(t, lines) or stage(t, gates),
                    'link': '' if links is not None else link_of(t, bridge), 'batch': lead, 'after': after})
    return out


SLOT_GATES = 'slot-gates'  # B852: <notes>/slot-gates/<task>.json while a slot's `done` waits for or runs its gate


def mark_slot_gate(c, tid: str, cwd, phase: str) -> None:
    """Record that `done` of `tid` (this process) is at `phase` of its gate: 'waiting' (`shared_tools.gate_wait`) or
    'testing'. Never fails `done`."""
    from agent_runner import plat
    try:
        pid = os.getpid()
        c.notes(SLOT_GATES, f'{tid}.json').write_text(json.dumps(
            {'tid': tid, 'cwd': str(cwd), 'slot': os.environ.get('AGENT_RUNNER_SLOT', ''), 'phase': phase,
             'pid': pid, 'start': plat.started(pid)}), encoding='utf-8')
    except Exception:  # noqa: BLE001
        pass


def clear_slot_gate(c, tid: str) -> None:
    try:
        c.notes(SLOT_GATES, f'{tid}.json').unlink(missing_ok=True)
    except Exception:  # noqa: BLE001
        pass


def slot_gates() -> list[dict]:
    """The slots' `done` gates alive now (a dead or killed one is left out), each with `slot_gate`: True."""
    from agent_runner.merge import gate_alive
    out = []
    d = S.C.notes(SLOT_GATES)
    for f in d.glob('*.json') if d.is_dir() else []:
        try:
            s = json.loads(f.read_text(encoding='utf-8'))
            if gate_alive(s):
                out.append({**s, 'slot_gate': True})
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    return out


def gate_phase(tid: str, slot: str, gates: list[dict]) -> str:
    """B852: 'testing', 'waiting' or '' for slot `slot` ('2') on task `tid`, from `gates` (`live_gates`): the slot
    gate of its task, or of that slot's worktree (a `done` run there for another id)."""
    for s in gates:
        if s.get('slot_gate') and (s.get('tid') == tid or (slot and str(s.get('slot')) == slot)):
            return 'waiting' if s.get('phase') == 'waiting' else 'testing'
    return ''
