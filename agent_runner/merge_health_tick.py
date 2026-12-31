"""F768/C110: merge health, the tick: when a check is due, one check, the command line."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Callable

from agent_runner.merge_health import HOUR, PAGE_ID, _mins, check, page
from agent_runner.merge_health_looks import drop_cleared, drop_old_item, queue_looks
from agent_runner.merge_health_runs import gather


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


def with_local_held(logs: dict[str, str], held: dict[str, list[dict]], now: float) -> dict[str, list[dict]]:
    """F884: this machine's memory records for its own runs beside the ssh hosts' records."""
    import socket
    from agent_runner import machine_budget
    me = f'({socket.gethostname()})'
    mine = [n for n in logs if n.endswith(me) and n not in held]
    if mine:
        recs = machine_budget.held(now=now)
        held.update({n: recs for n in mine})
    return held

def run_check(stamp: Path, log: Callable[[str], None] = print, logs: dict[str, str] | None = None,
              publish=None, now: float | None = None, run=None, home: Path | None = None, old_item=True) -> dict:
    """One check: report page and a look task per finding; asks nobody; never raises."""
    now = time.time() if now is None else now
    try:
        prev = json.loads(stamp.read_text())
    except (OSError, ValueError):
        prev = {}
    rec = {'at': now}
    try:
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps(rec))
        held = None
        if logs is None:
            held = {}
            logs = gather(log=log, held=held)
            held = with_local_held(logs, held, now)
        all_stats, found = check(logs, now, held)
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
        if old_item:
            (drop_old_item if old_item is True else old_item)(log)
        log(f'merge health: {len(all_stats)} run(s) checked, {len(found)} thing(s) off'
 + f'; report {link or src}')
        stamp.write_text(json.dumps(rec))
    except Exception as e:  # noqa: BLE001
        log(f'merge health: {e}')
    return rec


AT = [0.0]
OLD_DROPPED = [False]  # B1203: once per run process


def tick(log: Callable[[str], None] = print) -> None:
    """From the run loop: at most once a minute look at the stamp; a due check runs in a thread."""
    if time.time() - AT[0] < 60:
        return
    AT[0] = time.time()
    import threading
    if not OLD_DROPPED[0]:  # B1203: the stamp is shared, so the check may never run here: drop this plan's old ask
        OLD_DROPPED[0] = True
        threading.Thread(target=drop_old_item, args=(log,), daemon=True).start()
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
