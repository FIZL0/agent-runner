"""F911: ended sessions' scratch folders (claude-<uid>/s/<12 digits>)."""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import waste_disk  # noqa: E402

fails = 0


def check(what, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + what)
    fails += not ok


with tempfile.TemporaryDirectory() as t:
    root = Path(t)
    s = root / 'claude-1000' / 's'
    old, new, busy, odd = s / '000000000001', s / '000000000002', s / '000000000003', s / 'notascratch'
    other = root / 'claude-x' / 's' / '000000000004'
    for d in (old, new, busy, odd, other):
        (d / 'scratchpad').mkdir(parents=True)
        (d / 'scratchpad' / 'f').write_text('x' * 100)
    now = time.time()
    ago = now - waste_disk.IDLE - 60
    for d in (old, busy, odd, other):
        for p in (d / 'scratchpad' / 'f', d / 'scratchpad', d):
            os.utime(p, (ago, ago))
    found = waste_disk.scratch_folders([root])
    check('finds only claude-<uid>/s/<12 digits>', sorted(found) == sorted([old, new, busy]))
    ended = waste_disk.ended_scratch([root], now, [str(busy.resolve() / 'scratchpad')])
    check('old idle one is ended', old in ended)
    check('recent one is kept', new not in ended)
    check('one a process works in is kept', busy not in ended)
    link = s / '000000000009'
    link.symlink_to(old)
    check('a symlink is not followed', link not in waste_disk.scratch_folders([root]))
    link.unlink()
    proc = root / 'proc'
    proc.mkdir()
    gone = waste_disk.clean_scratch([root], now, proc=proc)
    check('clean removes the ended ones only', not old.exists() and not busy.exists() and new.exists() and odd.exists())
    check('clean tells their size', {g['path'] for g in gone} == {str(old), str(busy)} and all(g['size'] == 100 for g in gone))
    pid = proc / '42'
    pid.mkdir()
    (pid / 'cwd').symlink_to(new)
    check('used_paths reads cwd links', str(new) in waste_disk.used_paths(proc))

sys.exit(1 if fails else 0)
