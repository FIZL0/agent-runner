#!/usr/bin/env python3
"""F539: the run app's composer menu (web_commands.slash_commands) for a control session on Claude Code and on
another provider (the harness loop), and the slash commands the harness loop's brief teaches it."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from _check import check, eq, git, report

from agent_runner import chat_commands, state as S
from agent_runner.config import Config
from agent_runner import web as W


def repo(tmp: Path, model: str) -> Path:
    r = tmp / 'repo'
    if not r.exists():
        (r / 'plan').mkdir(parents=True)
        git(r, 'init', '-q', '-b', 'main')
        (r / '.gitignore').write_text('.runner/\nrunner.local.toml\n', encoding='utf-8')
        (r / 'plan' / 'TODO.md').write_text('# TODO\n', encoding='utf-8')
        (r / '.claude' / 'skills' / 'tidy').mkdir(parents=True)
        (r / '.claude' / 'skills' / 'tidy' / 'SKILL.md').write_text(
            '---\nname: tidy\ndescription: Tidy the repo\n---\nTidy it.\n', encoding='utf-8')
        git(r, 'add', '-A')
        git(r, 'commit', '-qm', 'start')
    (r / 'runner.toml').write_text(f'[models]\ncontrol = "{model}"\n', encoding='utf-8')
    S.init(r)
    S.share(C=Config(r))
    return r


def test_menus(tmp: Path):
    print('the menu on copilot, and on Claude Code')
    r = repo(tmp, 'copilot:gpt-5')
    names = [c['name'] for c in W.slash_commands('')]
    eq(names[:4], ['run', 'since', 'new', 'control'], 'a copilot chat lists the runner\'s own first')
    for n in ('pause', 'stop', 'slots', 'model', 'tidy'):
        check(n in names, f'and /{n}', names)
    check('clear' not in names and 'follow' not in names, 'not Claude Code\'s own', names)
    desc = {c['name']: c['desc'] for c in W.slash_commands('')}
    eq(desc['model'], chat_commands.MODEL_DESC, '/model says what it sets')
    eq(desc['tidy'], 'Tidy the repo', 'a skill under .claude with its description')
    b = chat_commands.brief('agent-runner', r)
    check('- /since: ' in b and 'since --all' in b, 'the brief says what /since does', b)
    check('- /model: ' in b and 'runner.local.toml' in b, 'and /model', b)
    check(f'- /tidy: read `{r / ".claude" / "skills" / "tidy" / "SKILL.md"}`' in b, 'and the skill, by its file', b)
    check('not available on this provider' in b, 'and to say plainly a Claude Code one is not here', b)
    import re
    import subprocess
    from agent_runner.config import runner_cmd
    since = re.search(r'- /since: .*?`agent-runner (since --all)', b)
    p = subprocess.run([*runner_cmd(), *since[1].split()], cwd=str(r), capture_output=True, text=True, timeout=60)
    check(p.returncode == 0, '/since: the command it is told to run works there', p.stdout + p.stderr)
    (r / 'runner.local.toml').write_text('[models]\ncontrol = "codex:gpt-6-sol"\n', encoding='utf-8')
    eq(Config(r).models['control'], 'codex:gpt-6-sol', '/model: the edit it is told to make sets [models] control')
    (r / 'runner.local.toml').unlink()
    repo(tmp, 'opus')
    names = [c['name'] for c in W.slash_commands('')]
    check('clear' in names and 'follow' in names and 'model' in names, 'on Claude Code: its own too', names)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix='agent-runner-web-commands-', ignore_cleanup_errors=True) as d:
        return report([lambda: test_menus(Path(d).resolve())])


if __name__ == '__main__':
    sys.exit(main())
