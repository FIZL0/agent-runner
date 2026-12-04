"""F619: the PowerShell launcher beside the installed exe, and the run picker's git reads asked once."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent_runner import ps_launcher as L  # noqa: E402
from agent_runner import config as CF  # noqa: E402

fails = 0


def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name)
    fails += not ok


with tempfile.TemporaryDirectory() as d:
    exe = str(Path(d) / 'agent-runner.exe')
    py = r"C:\Users\o'neil\uv\tools\agent-runner\Scripts\python.exe"
    check('not on Linux', L.keep(exe, py, windows=False, clone=False) is None)
    check('not from a clone', L.keep(exe, py, windows=True, clone=True) is None)
    check('not without an exe', L.keep('', py, windows=True, clone=False) is None)
    f = L.keep(exe, py, windows=True, clone=False)
    check('written beside the exe', f == Path(d) / 'agent-runner.ps1' and f.is_file())
    text = f.read_text(encoding='utf-8-sig')
    check('names the python, quote doubled', r"$py = 'C:\Users\o''neil\uv" in text)
    check('runs the module with the args', '& $py -m agent_runner @args' in text)
    check('falls back to the exe', "Join-Path $PSScriptRoot 'agent-runner.exe'" in text and '& $exe @args' in text)
    check('passes piped input on', '$input | & $py -m agent_runner @args' in text)
    check('keeps the exit code', text.rstrip().endswith('exit $LASTEXITCODE'))
    check('starts with a BOM for PowerShell 5.1', f.read_bytes().startswith(b'\xef\xbb\xbf'))
    check('not written again when the same', L.keep(exe, py, windows=True, clone=False) is None)
    check('written again for another python', L.keep(exe, 'C:/other/python.exe', windows=True, clone=False) == f)
    check('none without the install own python.exe', L.keep(exe, None, windows=True, clone=False) is None)

calls = []
real = CF.keep_local_ignored
CF.keep_local_ignored = lambda root: calls.append(root)
try:
    CF._LOCAL_KEPT.discard('/x/f619')
    CF._keep_local_ignored_once(Path('/x/f619'))
    CF._keep_local_ignored_once(Path('/x/f619'))
    check('local settings ignore kept once per clone', len(calls) == 1)
finally:
    CF.keep_local_ignored = real

from agent_runner import cmds, git_memo, picker_reads  # noqa: E402
seen = []
orig = (cmds.device_sessions, cmds.picker_rows, cmds.run_info, cmds.run_facts)
cmds.device_sessions = lambda: seen.append(bool(git_memo.ON)) or []
cmds.picker_rows = lambda projects, here, *a, known=(): seen.append(bool(git_memo.ON)) or []
cmds.run_info = lambda root: seen.append(bool(git_memo.ON)) or {}
cmds.run_facts = lambda root, run: seen.append(bool(git_memo.ON)) or {}
try:
    picker_reads.rows(None, ())
    row = {'root': '/x'}
    picker_reads.refresh_row(row)
    check('picker reads inside one git_memo scope', seen == [True] * 4 and not git_memo.ON)
finally:
    cmds.device_sessions, cmds.picker_rows, cmds.run_info, cmds.run_facts = orig

sys.exit(1 if fails else 0)
