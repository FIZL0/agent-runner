"""F619: the PowerShell launcher, `agent-runner.ps1` beside the installed `agent-runner.exe` on Windows.

uv's agent-runner.exe is an unsigned launcher, and on a machine with endpoint protection (the work laptop)
each start of it is scanned: 1.5 to 11 s before Python even starts, where the signed python.exe of the same
install starts in 0.2 s. PowerShell runs a .ps1 before an .exe of the same name in the same folder, so this
launcher, which starts that python.exe with `-m agent_runner`, makes the typed `agent-runner` quick there.
cmd.exe still runs the .exe, and the runner calls itself through python already (`config.runner_cmd`).
"""
from __future__ import annotations

import shutil
from pathlib import Path

NAME = 'agent-runner.ps1'


def launcher_text(python: str) -> str:
    """The launcher for the install whose interpreter is `python`; the .exe beside it when that is gone."""
    py = python.replace("'", "''")
    return (f"# Written by agent-runner (F619): starts it through its signed python.exe, which starts in a fraction\n"
            f"# of the time of agent-runner.exe on a machine that scans unsigned programs. It is written again when missing.\n"
            f"$py = '{py}'\n"
            "if (-not (Test-Path -LiteralPath $py)) { $py = $null }\n"
            "$exe = Join-Path $PSScriptRoot 'agent-runner.exe'\n"
            "if ($MyInvocation.ExpectingInput) {\n"
            "    if ($py) { $input | & $py -m agent_runner @args } else { $input | & $exe @args }\n"
            "} elseif ($py) { & $py -m agent_runner @args } else { & $exe @args }\n"
            "exit $LASTEXITCODE\n")


def keep(exe: str | None = None, python: str | None = None, windows: bool | None = None,
         clone: bool | None = None) -> Path | None:
    """Write the launcher beside the installed exe when it is missing or names another python; the file written,
    or None (not Windows, a clone's `./run`, no exe on PATH, or a folder it cannot write)."""
    from agent_runner import plat
    from agent_runner.config import CLONE_ENTRY
    if not (plat.WINDOWS if windows is None else windows):
        return None
    if CLONE_ENTRY.exists() if clone is None else clone:
        return None
    exe = exe if exe is not None else shutil.which('agent-runner')
    if not exe or Path(exe).suffix.lower() != '.exe':
        return None
    if python is None:  # the install's own python.exe, never that of another Python that ran this command
        venv = next((p for p in Path(__file__).resolve().parents if (p / 'pyvenv.cfg').is_file()), None)
        if venv is None or not (venv / 'Scripts' / 'python.exe').is_file():
            return None
        python = str(venv / 'Scripts' / 'python.exe')
    f = Path(exe).with_name(NAME)
    text = launcher_text(python)
    try:
        if f.is_file() and f.read_text(encoding='utf-8-sig') == text:
            return None
        f.write_text(text, encoding='utf-8-sig')  # with a BOM, so Windows PowerShell 5.1 reads it as UTF-8
    except OSError:
        return None
    return f
