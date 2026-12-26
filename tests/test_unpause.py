"""F858a: `agent-runner unpause` sends the run the same key as `pause --off`, and the help says so.

    python3 tests/test_unpause.py
"""
from __future__ import annotations

import io
from contextlib import redirect_stdout
from unittest import mock

from _check import check, eq, report

from agent_runner import cli, cmds  # noqa: E402


def sent_by(argv: list[str]) -> list:
    got: list = []
    with mock.patch.object(cmds, 'init'), mock.patch.object(cmds, 'run_up', return_value=True), \
            mock.patch.object(cmds, 'C', mock.Mock(command='agent-runner')), \
            mock.patch.object(cmds, 'send_key', side_effect=lambda *k: got.append(k)), redirect_stdout(io.StringIO()):
        rc = cli.main(argv)
    eq(rc, 0, f'{argv} returns 0')
    return got


def test_same_key():
    off = sent_by(['pause', '--off'])
    un = sent_by(['unpause'])
    check(bool(off), 'pause --off sends a key', off)
    eq(un, off, 'unpause sends the same key as pause --off')


def test_help_words():
    out = io.StringIO()
    with redirect_stdout(out):
        cli.main(['unpause', '--help'])
    check('pause --off' in out.getvalue(), 'unpause --help names pause --off', out.getvalue())
    top = cli.__doc__ or ''
    src = open(cli.__file__, encoding='utf-8').read()
    check('agent-runner unpause' in src + top, 'top-level help lists unpause')
    check('freeze running agents' in src, 'top-level help says pause freezes the agents')


if __name__ == '__main__':
    raise SystemExit(report([test_same_key, test_help_words]))
