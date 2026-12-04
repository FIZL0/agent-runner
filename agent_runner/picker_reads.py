"""F619: the run picker's reads, each git question asked once (`git_memo.reads`).

On Windows each git process costs about 80 ms, and reading the projects' settings asked the same few questions
many times: gathering the picker's rows took about 7 s on the work laptop, 1.5 s with this.
"""
from __future__ import annotations

from pathlib import Path

from agent_runner import git_memo


def rows(here: Path | None, known) -> list[dict]:
    """The run picker's rows for this device (`cmds.picker_rows` of `cmds.device_sessions`)."""
    from agent_runner import cmds
    with git_memo.reads():
        return cmds.picker_rows(cmds.device_sessions(), here, known=known)


def refresh_row(row: dict) -> None:
    """`cmds.refresh_row`: the picked row read again, its run and the facts shown for it."""
    from agent_runner import cmds
    with git_memo.reads():
        cmds.refresh_row(row)
