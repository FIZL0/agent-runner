"""F797: sudo once for a Needs you item's steps. Its steps' commands that hold `sudo` run, in order, on the machine each
step names (ssh for another host), each `sudo` given the password the person typed through `sudo -A` (an askpass
helper that reads it from fd 3). Only the
listed commands run; a failed one stops the rest. The password goes to sudo alone: it is never stored,
logged, put on a command line or handed to an agent, and every output has it masked before it leaves."""
from __future__ import annotations

import re
import shlex
import subprocess as sp

TIMEOUT = 600  # seconds one step may take
OUT_MAX = 20000  # characters of a step's output kept
HERE = ('', 'this machine', 'here', 'localhost', 'local')
# sudo where a command starts (line start, after ; & && || or a subshell's '('): an argument named sudo ('echo sudo')
# or a sudo reading a pipe never gets the password
SUDO = re.compile(r'(?:^|(?<=[;&(\n|!]))(\s*)sudo(?=\s)')  # also after a pipe: askpass reads fd 3, not the pipe
# Put before a step with sudo: a throw-away askpass helper (it holds no password) that reads one line from fd 3.
ASKPASS = """h=$(mktemp) || exit 1
trap 'rm -f "$h"' EXIT
cat >"$h" <<'ASKPASS_END'
#!/bin/sh
IFS= read -r p <&3 && printf '%s\\n' "$p"
ASKPASS_END
chmod 700 "$h"
export SUDO_ASKPASS="$h"
exec 3<&0 </dev/null
"""


def sudo_steps(detail: dict) -> list[dict]:
    """The steps of a Needs you item (need_detail.asks_file's dict) that run: [{n, cmd, on}], n from 1, only when
    a step's command holds sudo (else [], and no button shows)."""
    more = detail.get('step_more') or []
    out = [{'n': j + 1, 'cmd': m['cmd'], 'on': (m.get('on') or '').strip()}
           for j, m in enumerate(more) if isinstance(m, dict) and isinstance(m.get('cmd'), str) and m['cmd'].strip()]
    return out if any(SUDO.search(s['cmd']) for s in out) else []


def argv(cmd: str, on: str) -> tuple[list[str], int]:
    """The argv a step runs and how many times sudo reads the password: each `sudo` that starts a command becomes
    `sudo -k -A`. The password lines come on the step's stdin, which the wrapper moves to fd 3 for the askpass
    helper alone: the step's commands read /dev/null, so none but sudo can take a password line by accident, and
    sudo closes fd 3 for the command it runs."""
    n = len(SUDO.findall(cmd))
    line = SUDO.sub(r"\1sudo -k -A", cmd)  # -k: it always asks, never a cached sign-in
    if n:
        line = ASKPASS + line
    if on.lower() in HERE:
        return ['bash', '-c', line], n
    return ['ssh', '-o', 'BatchMode=yes', on, 'bash -c ' + shlex.quote(line)], n


def _mask(text: str, password: str) -> str:
    return text.replace(password, '***') if password else text


def _seen(out: str, expect: list[str]) -> list[dict]:
    """Each 'What you should see' line, and whether the output holds it (its words, case aside)."""
    low = ' '.join(out.lower().split())
    return [{'text': e, 'seen': ' '.join(e.lower().split()).strip(' .') in low} for e in expect]


def run_steps(detail: dict, password: str, run=sp.run) -> dict:
    """Run the item's steps with `password`: {ok, out, steps: [{n, cmd, on, code, out}], expect: [{text, seen}]}.
    `run` is subprocess.run (tests give their own)."""
    steps = sudo_steps(detail)
    if not steps:
        return {'ok': False, 'out': 'This item has no step with sudo to run.', 'steps': [], 'expect': []}
    if not password or '\n' in password:
        return {'ok': False, 'out': 'Type the sudo password first.', 'steps': [], 'expect': []}
    done, ok = [], True
    try:
        for s in steps:
            a, n = argv(s['cmd'], s['on'])
            try:
                p = run(a, input=(password + '\n') * n, capture_output=True, text=True, timeout=TIMEOUT)
                code, out = p.returncode, (p.stdout or '') + (p.stderr or '')
            except sp.TimeoutExpired:
                code, out = 124, f'stopped after {TIMEOUT} seconds'
            except OSError as e:
                code, out = 127, f'could not start: {type(e).__name__}'
            done.append({**s, 'code': code, 'out': _mask(out, password)[-OUT_MAX:]})
            if code != 0:
                ok = False
                break
    finally:
        password = ''  # noqa: F841 - forgotten here; nothing else holds it
    said = '\n'.join(x['out'] for x in done)
    first = f"Step {done[-1]['n']} failed (exit {done[-1]['code']}); the steps after it did not run." if not ok else \
        f'{len(done)} step{"s" if len(done) > 1 else ""} ran.'
    return {'ok': ok, 'out': first, 'steps': done, 'expect': _seen(said, detail.get('expect') or [])}
