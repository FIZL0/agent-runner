"""F843: Runner Home's Use spare limit switch for every project on this machine. The value is saved in the device file
(~/.config/agent-runner/runner.toml, where setting_words puts run.spare_limit); a project's own runner.local.toml
(`agent-runner spare now` writes there) overrides it, and Home says so."""
from __future__ import annotations

import tomllib
from pathlib import Path

from agent_runner import device_settings

WORDS = {'off': False, 'near': True, 'now': 'now'}   # the switch's choices -> the setting's value


def choice_of(v) -> str:
    return 'now' if v == 'now' else 'near' if v is True else 'off'


def device_choice() -> str:
    """The device file's choice (Off when it says nothing)."""
    try:
        for v in device_settings.device_values():
            if (v['table'], v['key']) == ('run', 'spare_limit'):
                return choice_of(v['value'])
    except (OSError, tomllib.TOMLDecodeError):
        pass
    return 'off'


def override_of(root: Path) -> str:
    """The choice a project's runner.local.toml sets for itself, or '' when it sets none."""
    try:
        from agent_runner.config import LOCAL
        f = Path(root) / LOCAL
        if not f.is_file():
            return ''
        data = tomllib.loads(f.read_text(encoding='utf-8'))
        data = data['agent-runner'] if isinstance(data.get('agent-runner'), dict) else data
        run = data.get('run')
        return choice_of(run['spare_limit']) if isinstance(run, dict) and 'spare_limit' in run else ''
    except (OSError, tomllib.TOMLDecodeError, ImportError):
        return ''


def state(roots: dict[str, Path]) -> dict:
    """{'device': choice, 'overrides': {project key: choice}} for the projects `roots` (key -> root)."""
    return {'device': device_choice(),
            'overrides': {k: o for k, r in roots.items() if (o := override_of(r))}}


def set_device(choice: str) -> str:
    if choice not in WORDS:
        raise ValueError(f'spare limit is off, near or now, not {choice!r}')
    v = WORDS[choice]
    device_settings.set_device('run.spare_limit', 'now' if v == 'now' else 'true' if v else 'false')
    return choice
