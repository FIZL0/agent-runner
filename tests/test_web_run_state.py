"""B1241: after a stop and a start, the run page shows the new run as up within seconds: a refresh does not draw the
last page's 'Not up' from the kept snapshot, and a fresh run's events stream says whether it is up before its first full
snapshot is built (which takes long while merges load the machine)."""
from __future__ import annotations

import json
import random
import sys
import threading
import time
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from _check import check, eq, report  # noqa: E402
from _web import fake_repo, in_tmp, logic_js  # noqa: E402

from agent_runner import plat  # noqa: E402
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from agent_runner import web as W  # noqa: E402
from agent_runner import web_snapshot as WS  # noqa: E402


def test_kept_snapshot():
    down = {'up': False, 'run': {'state': 'Not up', 'say': 'Not up', 'tone': ''}, 'status': ['no run is up'], 'queue': []}
    got = logic_js([['snapKept', down], ['runPill', {'status': [], 'queue': []}]])
    kept = got[0] or {}
    check('up' not in kept and 'run' not in kept, "a kept snapshot leaves out whether the run was up: it may be old", kept)
    eq(got[1], {'text': '', 'cls': ''}, 'with no live snapshot yet the state pill says nothing, not Not up')
    eq(kept.get('status'), ['no run is up'], 'the rest of the kept snapshot still draws at once')


def first_event(url: str, wait: float) -> tuple[float, str]:
    """(seconds until the events stream's first snapshot line, that line)."""
    t = time.monotonic()
    with urllib.request.urlopen(url, timeout=wait) as r:
        for raw in r:
            line = raw.decode('utf-8')
            if line.startswith('data: '):
                return time.monotonic() - t, line[6:].strip()
    return wait, ''


@in_tmp
def test_glance_first(tmp: Path):
    fake_repo(tmp)
    lock = plat.lock(S.C.notes('run.lock'))  # a run is up here
    real, slow = U.snapshot, threading.Event()

    def heavy(*a, **k):
        slow.wait(8)  # the first full snapshot of a run that starts beside many merges
        return real(*a, **k)
    srv = None
    try:
        with mock.patch.object(U, 'snapshot', heavy):
            srv = W.serve('tok', 0, '127.0.0.1')
            port = srv.server_address[1]
            secs, line = first_event(f'http://127.0.0.1:{port}/events?t=tok', 20)
            slow.set()
        check(secs < 3, 'the events stream says something within seconds, before the full snapshot is built', f'{secs:.1f} s')
        check('"up": true' in line, 'what it says first is that the run is up', line[:200])
    finally:
        slow.set()
        if srv:
            srv.stop()
        if lock:
            lock.close()


def run_snap(state, seq, slots=3, boot='b1'):
    run = {'state': state, 'say': state, 'tone': {'Running': 'ok', 'Stopping': 'bad', 'Paused': 'warn'}.get(state, ''),
           'stopping': state == 'Stopping', 'paused': state == 'Paused'}
    card = ['stop_undo' if state == 'Stopping' else 'stop', 'go_on' if state == 'Paused' else 'pause']
    return {'up': True, 'boot': boot, 'seq': seq, 'run': run, 'slots': slots, 'card': card, 'shown': []}


def test_out_of_order():
    """B1299b: snapshots that come late (by stream or by poll) never draw an older state after a press, and the
    header's pill and the Run card say the same."""
    want = {'go_on': {'paused': False}, 'stop_undo': {'stopping': False}, 'slot_remove': {'slots': 2}}
    for key, before, after in [('go_on', run_snap('Paused', 5), run_snap('Running', 7)),
                               ('stop_undo', run_snap('Stopping', 5), run_snap('Running', 7)),
                               ('slot_remove', run_snap('Running', 5, 3), run_snap('Running', 7, 2))]:
        press = {'key': key, 'cid': 'c1', 'at': 1000, 'want': want[key]}
        for how in ('stream', 'poll'):
            # the press, then the snapshot that agrees, then one built before the press arrives late
            steps = logic_js([['snapFeed', [before, after, before], [press], 2000]])[0] or []
            check(len(steps) == 3, f'{key} by {how}: three snapshots fed', steps)
            last = steps[-1] if steps else {}
            check(last.get('state') == after['run']['state'] and last.get('slots') == after['slots'],
                  f'{key} by {how}: a late older snapshot does not flip the card back', steps)
            for i, st in enumerate(steps):
                check(st.get('pill') == st.get('state'), f'{key} by {how}, step {i}: the pill says what the Run card says', st)
    # a new boot's lower number is taken
    steps = logic_js([['snapFeed', [run_snap('Running', 9), run_snap('Paused', 1, boot='b2')], [], 2000]])[0] or []
    check(steps and steps[-1].get('state') == 'Paused', 'a new boot starts its numbers again', steps)
    # after 15 s with no agreeing snapshot it asks for a fresh one before showing the old state
    press = {'key': 'go_on', 'cid': 'c1', 'at': 0, 'want': {'paused': False}}
    steps = logic_js([['snapFeed', [run_snap('Paused', 5)], [press], 16000]])[0] or []
    check(steps and steps[0].get('state') == 'Running' and steps[0].get('ask'),
          'after its 15 s the held press asks for a fresh snapshot and keeps its state meanwhile', steps)
    # the answer to a run control sets the run's state at once
    got = logic_js([['ctlAfter', run_snap('Stopping', 5), {'ok': True, 'after_seq': 5,
                                                          'after': {'up': True, 'run': {'state': 'Running', 'say': 'Running', 'tone': 'ok'}}}]])[0] or {}
    check((got.get('run') or {}).get('state') == 'Running' and (got.get('run') or {}).get('stopping') is False,
          "a run control's answer sets the run's state at once", got)


@in_tmp
def test_live_late(tmp: Path):
    """T318: the live server on a loaded machine (a slow snapshot maker, state changing as it goes); snapshots taken
    by the events stream and by polls, then handed to the page late and out of order: it ends on the newest state
    and never steps back to an older one."""
    fake_repo(tmp)
    lock = plat.lock(S.C.notes('run.lock'))
    turn = {'n': 0}
    states = ['Running', 'Paused', 'Stopping', 'Running']

    def slow(*a, **k):
        time.sleep(0.4)  # a loaded machine: each build takes long
        turn['n'] += 1
        return run_snap(states[turn['n'] % len(states)], 0, slots=turn['n'])
    srv, got, stop = None, [], threading.Event()
    try:
        tick = mock.patch.object(WS, 'TICK', 0.3)  # builds follow each other closely, as when the state keeps changing
        tick.start()
        srv = W.serve('tok', 0, '127.0.0.1', snap=slow)
        port = srv.server_address[1]

        def poller():
            while not stop.is_set():
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/snapshot?t=tok', timeout=10) as r:
                        got.append(json.loads(r.read()))
                    time.sleep(0.2)
                except Exception:  # noqa: BLE001 - a dropped poll is fine under load
                    pass

        def stream():
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/events?t=tok', timeout=10) as r:
                    for raw in r:
                        if stop.is_set():
                            return
                        line = raw.decode('utf-8')
                        if line.startswith('data: '):
                            s = json.loads(line[6:])
                            if 'seq' in s:
                                got.append(s)
            except Exception:  # noqa: BLE001 - the stream ends when the server stops
                pass
        ts = [threading.Thread(target=poller, daemon=True) for _ in range(3)] + [threading.Thread(target=stream, daemon=True)]
        for t in ts:
            t.start()
        time.sleep(4)
        stop.set()
    finally:
        stop.set()
        if srv:
            srv.stop()
        mock.patch.stopall()
        if lock:
            lock.close()
    snaps = [s for s in got if isinstance(s, dict) and s.get('seq')]
    check(len({s['seq'] for s in snaps}) >= 3, 'the live server gave several numbered snapshots',
          sorted({s['seq'] for s in snaps}))
    random.Random(318).shuffle(snaps)  # arriving late, in any order
    steps = logic_js([['snapFeed', snaps, [], 2000]])[0] or []
    newest = max(snaps, key=lambda s: s['seq']) if snaps else {}
    shown, best = [], 0
    for s in snaps:  # the seq each step shows: it only ever rises
        best = max(best, s['seq'])
        shown.append(best)
    check(steps and steps[-1].get('slots') == newest.get('slots'), 'the page ends on the newest snapshot', steps[-3:])
    check(all(st.get('slots') == next(x for x in snaps if x['seq'] == b)['slots'] for st, b in zip(steps, shown)),
          'no late snapshot draws an older state', list(zip(shown, [st.get('slots') for st in steps])))
    check(all(st.get('pill') == st.get('state') for st in steps), 'the pill and the Run card agree all along', steps)


if __name__ == '__main__':
    raise SystemExit(report([test_kept_snapshot, test_glance_first, test_out_of_order, test_live_late]))
