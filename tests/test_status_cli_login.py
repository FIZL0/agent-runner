"""B1079: `run status` from the command line, in a project whose run is not up and with HOME an empty folder,
says the Claude login line and does not crash (claude_login_line read the config before init() set it)."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, git, report, run  # noqa: E402


def test_status_empty_home():
    with tempfile.TemporaryDirectory() as t:
        repo, home = Path(t) / 'repo', Path(t) / 'home'
        repo.mkdir()
        home.mkdir()
        git(repo, 'init', '-q')
        (repo / 'runner.toml').write_text('[run]\nslots = 1\n', encoding='utf-8')
        git(repo, 'add', '.')
        git(repo, 'commit', '-q', '-m', 'x')
        env = {k: v for k, v in os.environ.items() if not k.startswith(('AGENT_RUNNER', 'CLAUDE'))}
        env.update(HOME=str(home), XDG_CONFIG_HOME=str(home / '.config'))
        r = run(repo, 'status', env=env, timeout=120)
        check(r.returncode == 0 and 'Traceback' not in r.stderr, 'status runs', r.stderr[-600:])
        check('no run is up' in r.stdout.lower() and 'claude auth login' in r.stdout, 'says no run is up, and the login line', r.stdout[-400:])


if __name__ == '__main__':
    sys.exit(report([test_status_empty_home]))
