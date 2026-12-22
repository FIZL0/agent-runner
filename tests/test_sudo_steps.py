"""F797: sudo once for a Needs you item's steps (agent_runner/sudo_steps.py).

    python3 tests/test_sudo_steps.py
"""
from __future__ import annotations

import os
import stat
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import sudo_steps as SS  # noqa: E402

PW = 'hunter2-sekrit'
# A stand-in sudo: `-k -A` asks the askpass helper, refuses a wrong password, then runs the rest.
FAKE_SUDO = f"""#!/bin/sh
[ "$1 $2" = '-k -A' ] || {{ echo "no -k -A" >&2; exit 9; }}
shift 2
pw=$("$SUDO_ASKPASS")
[ "$pw" = '{PW}' ] || {{ echo "sudo: wrong password" >&2; exit 1; }}
exec "$@" 3<&-
"""


def detail(*cmds, expect=()):
    return {'step_more': [{'cmd': c, 'on': ''} if c else {} for c in cmds], 'expect': list(expect)}


def test_only_listed_run() -> None:
    """Only the item's listed commands run, in order, each sudo rewritten to read stdin; ssh for another host."""
    seen = []

    def run(a, **k):
        seen.append((a, k['input']))
        return mock.Mock(returncode=0, stdout='ok\n', stderr='')
    d = {'step_more': [{'cmd': 'sudo systemctl restart x', 'on': ''}, {}, {'cmd': 'echo hi && sudo a; sudo b', 'on': 'mini'}],
         'expect': ['ok']}
    r = SS.run_steps(d, PW, run=run)
    check(r['ok'], 'both steps ran', r)
    eq(len(seen), 2, 'exactly the two listed commands ran')
    eq(seen[0][0][:2], ['bash', '-c'], 'step 1 runs here')
    check(seen[0][0][2].endswith('sudo -k -A systemctl restart x') and seen[0][0][2].startswith(SS.ASKPASS),
          'step 1 asks through the askpass helper', seen[0][0])
    eq(seen[0][1], PW + '\n', 'the password goes once to its one sudo, on stdin')
    eq(seen[1][0][:4], ['ssh', '-o', 'BatchMode=yes', 'mini'], 'step 3 runs on the host it names')
    eq(seen[1][1], (PW + '\n') * 2, 'once per sudo of the step')
    check(all(PW not in ' '.join(a) for a, _ in seen), 'the password is on no command line')
    eq(r['expect'], [{'text': 'ok', 'seen': True}], "'What you should see' is checked against the output")
    eq(SS.sudo_steps(detail('echo plain')), [], 'an item with no sudo gets no button')
    eq(SS.sudo_steps(detail('pseudo x')), [], "'pseudo' is not sudo")
    eq(SS.argv('echo sudo; grep sudo f', ''), (['bash', '-c', 'echo sudo; grep sudo f'], 0),
       'a sudo that is an argument gets no password')
    eq(SS.argv('grep a f | sudo tee x', '')[1], 1, 'a sudo reading a pipe gets it (through askpass, not stdin)')
    eq(SS.argv('a && sudo b || sudo c', '')[1], 2, 'a sudo after && or || gets it')
    eq(SS.run_steps(detail('echo x'), PW, run=run)['ok'], False, 'nothing runs for an item without sudo')
    eq(len(seen), 2, '... and no command ran')


def test_real_run() -> None:
    """A real bash run with a stand-in sudo: a failed step stops the rest and shows its output; the password is in no
    answer, and in no file under the run's folder afterwards."""
    with tempfile.TemporaryDirectory() as t:
        b = Path(t) / 'bin'
        b.mkdir()
        (b / 'sudo').write_text(FAKE_SUDO)
        (b / 'sudo').chmod(stat.S_IRWXU)
        mark = Path(t) / 'third'
        with mock.patch.dict(os.environ, {'PATH': f'{b}:{os.environ["PATH"]}'}):
            r = SS.run_steps(detail(f'sudo touch {t}/first', 'sudo sh -c "echo broke $0 >&2; exit 3"',
                                    f'touch {mark}', expect=['never']), PW)
            eq([s['code'] for s in r['steps']], [0, 3], 'step 2 failed and step 3 never ran')
            check(not mark.exists() and (Path(t) / 'first').exists(), 'the file of step 3 is not there; step 1 ran')
            check('broke' in r['steps'][1]['out'] and 'Step 2 failed' in r['out'], 'the failed output shows', r)
            eq(r['expect'], [{'text': 'never', 'seen': False}], 'what was not seen says so')
            w = SS.run_steps(detail(f'sudo echo {PW}'), PW)
            check(w['ok'] and PW not in w['steps'][0]['out'] and '***' in w['steps'][0]['out'], 'an output that echoes it is masked', w)
            bad = SS.run_steps(detail('sudo true'), 'nope')
            check(not bad['ok'] and 'wrong password' in bad['steps'][0]['out'], 'a wrong password shows sudo saying so')
            got = Path(t) / 'got'
            s = SS.run_steps(detail(f'cat > {got}; sudo true; cat >> {got}', f'sudo tee {got}2'), PW)
            check(s['ok'] and got.read_text() == '' and (Path(t) / 'got2').read_text() == '',
                  'a command beside sudo, or run by it, reads nothing of the password', s)
        left = [p for p in Path(t).rglob('*') if p.is_file() and PW.encode() in p.read_bytes() and p.name != 'sudo']
        eq(left, [], 'the password is in no file afterwards')


if __name__ == '__main__':
    raise SystemExit(report([test_only_listed_run, test_real_run]))
