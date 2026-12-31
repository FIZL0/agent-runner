"""B1126: merge fails the runner can still fix itself, so nobody is asked about them.

(A gate failing only as the shared branch fails alone waits for its fix: F790's red_queue does that.) A first merge left in conflict parks without counting toward the parks that ask a
person: its next attempt starts fresh on the shared branch as it is (`conflict_redo`, `fresh_park`).
"""

from __future__ import annotations

import importlib.util
import json
import re
import time
from pathlib import Path

from agent_runner import sched
from agent_runner import state as S  # S.C: `init` sets it after this import
from agent_runner.state import log

FRESH = 'it conflicts with the shared branch and no fix session merged it; it starts again fresh on it: '


def fresh_done() -> dict:
    """{task: when its first conflict was let start again fresh}, from `<notes>/fresh-redo.json`."""
    try:
        d = json.loads(S.C.notes('fresh-redo.json').read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def conflict_redo(tid: str, why: str) -> str:
    """The why of a merge left in conflict: FRESH + why the first time, so its park is not counted (`fresh_park`)
    and the next attempt starts on the shared branch as it is now; a second conflict is asked about as before."""
    seen = fresh_done()
    if why.startswith(FRESH) or seen.get(tid):
        return why
    seen[tid] = time.time()
    try:
        S.C.notes('fresh-redo.json').write_text(json.dumps(seen, indent=1), encoding='utf-8')
    except OSError:
        return why
    return FRESH + why


def fresh_park(tid: str, wip: str, why: str) -> bool:
    """A park for a first conflict (`conflict_redo`) does not count toward the parks that ask a person."""
    if not why.startswith(FRESH):
        return False
    sched.forgive_park(tid, wip)
    log(f'{tid}: parked as {wip} for a conflict; it starts again fresh on the shared branch, nobody is asked yet')
    return True


# F903: a red batch keeps the riders whose files no failing suite covers (tools/test_since.py's map)
SUITE = re.compile(r'(?:FAILED|FAIL|failed)[^\n]*?\b(?:tests/)?(test_\w+)(?:\.py)?\b')


def failing_suites(names, why: str) -> set[str]:
    """The failing suites' stems (`test_x`), from `[run] failures`' names, else the gate's FAILED lines."""
    out = {m.group(1) for n in names or () if (m := re.search(r'(test_\w+?)(?:\.py)?$', str(n)))}
    return out or set(SUITE.findall(why or ''))


def load_map(root: Path):
    """tools/test_since.py's `pick(files, root)` in `root`, or None when the project has none."""
    p = Path(root) / 'tools' / 'test_since.py'
    if not p.is_file():
        return None
    try:
        spec = importlib.util.spec_from_file_location('_f903_test_since', p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.pick
    except Exception:  # noqa: BLE001 - any failure means: no map, split as before
        return None


def touching(tids, failing: set[str], files_of, pick, root) -> list[str] | None:
    """The tasks of `tids` whose files (`files_of(tid)`) map to a failing suite; None when it cannot tell
    (no failing suite named, no map, a task's files unknown)."""
    if not failing or pick is None:
        return None
    hit = []
    for t in tids:
        files = files_of(t)
        if files is None:
            return None
        try:
            suites = pick(files, str(root))
        except Exception:  # noqa: BLE001
            return None
        if suites is None or {Path(s).stem for s in suites} & failing:
            hit.append(t)
    return hit


def split_red(tid: str, riders, names, why: str, root: Path, base: str, git) -> list[str] | None:
    """The tasks of a red batch to put out (each in a turn of its own); the rest try again together. None
    when nothing can be kept (no map, no names, every task or none touches the failing suites): split as before."""
    def files_of(t):
        r = git('diff', '--name-only', f'{base}...task/{t}', cwd=root)
        return None if r.returncode else [l.strip() for l in r.stdout.splitlines() if l.strip()]
    tids = [tid, *riders]
    hit = touching(tids, failing_suites(names, why), files_of, load_map(root), root)
    if not hit or len(hit) == len(tids):
        return None
    return hit


def red_out(tid, riders, names, why, root, base, git, alone: set, log) -> list[str] | None:
    """merge.batch_test's split of a red batch: `split_red`'s tasks join `alone` (turns of their own) and the
    others try again together; None when it cannot tell, and then `tid` goes again alone, as before F903."""
    out = split_red(tid, riders, names, why, root, base, git)
    if out:
        alone.update(out)
        log(f'{tid}: the batch fails the gate; {", ".join(out)} touch the failing suites and merge in turns of '
            f'their own, the others try again together')
    else:
        log(f'{tid}: the batch fails the gate; {tid} again alone, the others in their own turns')
    return out
