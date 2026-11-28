"""F536: setup files its session as a control session (a run page chat) with the setup prompt as its first message."""
import subprocess
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import setup, setup_models  # noqa: E402


def test_files_control_session():
    text = setup.prompt(Path('/tmp/x'), 'pytest', False)
    seen = []

    def run(argv, cwd=None):
        seen.append(argv)
        return subprocess.CompletedProcess(argv, 0)
    with mock.patch.object(setup_models, 'claude_program', return_value='claude'), \
            mock.patch.object(setup.subprocess, 'run', side_effect=run):
        assert setup.open_chat(Path('/tmp/x'), text) == 0
    argv = seen[0]
    assert argv[-4:] == ['control', '--new', '--ask', text], argv


def test_falls_back():
    with mock.patch.object(setup_models, 'claude_program', return_value='claude'), \
            mock.patch.object(setup.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1)):
        assert setup.open_chat(Path('/tmp/x'), 'hi') is None
    with mock.patch.object(setup_models, 'claude_program', return_value=''):
        assert setup.open_chat(Path('/tmp/x'), 'hi') is None


if __name__ == '__main__':
    test_files_control_session()
    test_falls_back()
    print('ok')
