"""F824b: the session of an `(app use)` task (queued by the runner or by hand) gets the app-use brief of
agent_runner/app_user.py, from the project's `[app_user]` block; a task without the tag, or a project with no block,
gets nothing."""
from __future__ import annotations

from pathlib import Path

from agent_runner import app_user


def task_text(tid: str, todo: Path) -> str:
    """The plan line of task `tid` in `todo`, or ''."""
    try:
        for line in Path(todo).read_text(encoding='utf-8').splitlines():
            if f'**{tid}**' in line:
                return line
    except OSError:
        pass
    return ''


def section(text: str, raw: dict | None) -> str:
    """The app-use brief for the task line `text` under the parsed config `raw`, or '' when none applies."""
    if not app_user.tagged(text):
        return ''
    cfg = app_user.block(raw)
    if not cfg:
        return ('## App use\nThis project has no `[app_user]` block (start, shot, stop) in runner.toml: '
                'there is no way to run the app. Block the task asking the person to add one.')
    return app_user.brief(cfg, text)


def for_task(tid: str, todo: Path, raw: dict | None) -> str:
    """The app-use brief of task `tid` from the plan file `todo`, or ''."""
    return section(task_text(tid, todo), raw)
