"""F688: the daily clean-up of a project's main checkout (`[run] main_clean`).

Once a day while a run is up, and again (at most hourly) while free disk is under `[run] min_free_gb`, the run
runs a clean-up command in the main checkout, never while a merge holds the merge lock. Each run logs what it
freed; a failing or hanging command is logged and the run goes on.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
from pathlib import Path

DAY, LOW_EVERY, TIMEOUT = 86400, 3600, 3600
# "auto": a project's own clean-up, by the script it keeps (path in the checkout -> the command)
AUTO = (
    ('tools/context_prune.py', 'python3 tools/context_prune.py --delete && python3 tools/context_prune.py --empty'),
    ('tools/main_clean.py', 'python3 tools/main_clean.py'),
    ('tools/main_clean.sh', 'sh tools/main_clean.sh'),
)
EV_MAIN_CLEAN = 'main_clean'  # the event `since` shows: what a clean-up freed, or how it failed
BUSY = threading.Lock()  # one clean-up at a time


def command(setting, root: Path) -> str:
    """The command `[run] main_clean` = `setting` runs in `root`; '' for none (off, or "auto" with no script)."""
    if setting is False or setting is None or setting == '':
        return ''
    if setting == 'auto':
        return next((cmd for rel, cmd in AUTO if (root / rel).is_file()), '')
    return setting if isinstance(setting, str) else ''


def due(stamp: Path, now: float, low: bool) -> bool:
    """A day since the last clean-up (kept in `stamp`, so a restart does not run it again), or an hour when low."""
    try:
        last = float(json.loads(stamp.read_text(encoding='utf-8')).get('at', 0))
    except (OSError, ValueError, AttributeError):
        last = 0.0
    return now - last >= (LOW_EVERY if low else DAY)


def free_bytes(root: Path) -> int:
    try:
        return shutil.disk_usage(root).free
    except OSError:
        return 0


def run_once(cmd: str, root: Path, stamp: Path, log, merge_lock, now: float | None = None,
             run=subprocess.run) -> bool:
    """Run `cmd` in `root` unless a merge holds `merge_lock` (then the next pass tries again); logs what it freed
    or how it failed, as `log(text, EV_MAIN_CLEAN)`. True when it ran."""
    if not merge_lock.acquire(blocking=False):
        return False
    try:
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps({'at': now or time.time(), 'cmd': cmd}), encoding='utf-8')
        before = free_bytes(root)
        try:
            r = run(cmd, shell=True, cwd=root, capture_output=True, text=True, timeout=TIMEOUT)
            ok, why = r.returncode == 0, f'exit {r.returncode}: {(r.stderr or r.stdout or "").strip()[-300:]}'
        except (OSError, subprocess.SubprocessError) as e:
            ok, why = False, str(e)
        freed = (free_bytes(root) - before) / 1e9
        if ok:
            log(f'main clean-up ([run] main_clean): `{cmd}` freed {max(freed, 0):.1f} GB', EV_MAIN_CLEAN)
        else:
            log(f'main clean-up ([run] main_clean): `{cmd}` failed ({why}); the run goes on', EV_MAIN_CLEAN)
        return True
    except Exception as e:  # never stops the run
        log(f'main clean-up ([run] main_clean): {e}; the run goes on', EV_MAIN_CLEAN)
        return True
    finally:
        merge_lock.release()


def tick(setting, root: Path, stamp: Path, log, merge_lock, low: bool, now: float | None = None,
         wait: bool = False) -> bool:
    """From the run loop: start the clean-up in the background when due. True when one started."""
    cmd = command(setting, root)
    if not cmd or not due(stamp, now or time.time(), low) or not BUSY.acquire(blocking=False):
        return False

    def go():
        try:
            run_once(cmd, root, stamp, log, merge_lock, now)
        finally:
            BUSY.release()
    t = threading.Thread(target=go, daemon=True, name='main_clean')
    t.start()
    if wait:
        t.join()
    return True
