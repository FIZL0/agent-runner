"""F626: core.longpaths set on Windows before a worktree is made; link paths use '/'."""
import subprocess
import sys
import tempfile
from pathlib import Path, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner.config import link_path, long_paths  # noqa: E402

with tempfile.TemporaryDirectory() as t:
    subprocess.run(['git', 'init', '-q', t], check=True)
    assert long_paths(t, windows=False) is False
    assert long_paths(t, windows=True) is True
    out = subprocess.run(['git', 'config', 'core.longpaths'], cwd=t, capture_output=True, text=True).stdout
    assert out.strip() == 'true', out
assert link_path(PureWindowsPath('C:\\a\\b')) == 'C:/a/b'
assert link_path('a/b') == 'a/b'
print('ok')
