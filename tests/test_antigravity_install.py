"""F881b: Antigravity is listed in Settings and setup with agy missing, and its Install step runs the official
installer (mocked here), then `agy login`."""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import eq, report  # noqa: E402

from agent_runner import agents_here as AH  # noqa: E402
from agent_runner import antigravity as AG  # noqa: E402
from agent_runner import login as L  # noqa: E402
from agent_runner import provider_login as PL  # noqa: E402
from agent_runner import setup_models as SM  # noqa: E402

home = Path(tempfile.mkdtemp())
with mock.patch.object(AG, 'exe', return_value=''), mock.patch.dict('os.environ', {'HOME': str(home)}):
    print('agy missing: still listed')
    eq('antigravity' in [p['name'] for p in AH.providers({})], True, 'Settings Providers list it')
    with mock.patch.object(SM, 'claude_program', return_value=''):
        rows = {p: said for p, _, said in SM.rows(Path('.'), {})}
    eq('antigravity' in rows, True, 'setup lists it')
    eq(rows.get('antigravity', '').startswith('not installed'), True, 'setup says it is not installed')
    eq(SM.picked('antigravity'), ['antigravity'], 'setup takes it by name')
    eq(SM.picked(str(len(SM.LISTED))), ['antigravity'], 'and by number')
    eq(PL.argv('login-antigravity', {})[-2:], ['login', 'antigravity'], "Settings' Log in goes through the runner's login")

    print('Install runs the installer, then agy login')
    ran = []

    def run(argv):
        ran.append(argv)
        if argv == L.AGY_INSTALL:
            (home / '.local' / 'bin').mkdir(parents=True)
            (home / '.local' / 'bin' / 'agy').write_text('')
        return SimpleNamespace(returncode=0)
    ok, said = L.agy_login(run, say=lambda s: None)
    agy = str(home / '.local' / 'bin' / 'agy')
    eq((ok, ran), (True, [L.AGY_INSTALL, [agy, 'login']]), 'installed, then logged in')
    eq('https://antigravity.google/cli/install.sh' in L.AGY_INSTALL[-1], True, 'the official installer')
    ran.clear()
    eq(L.agy_login(run, say=lambda s: None)[0], True, 'again')
    eq(ran, [[agy, 'login']], 'installed already: no install')

home2 = Path(tempfile.mkdtemp())
with mock.patch.object(AG, 'exe', return_value=''), mock.patch.dict('os.environ', {'HOME': str(home2)}):
    print('a failed install says so and logs in nothing')
    ok, said = L.agy_login(lambda a: SimpleNamespace(returncode=1), say=lambda s: None)
    eq((ok, 'exited 1' in said), (False, True), 'not installed')
    with mock.patch.object(SM.login, 'agy_login', return_value=(False, 'x')):
        eq(SM.log_in(Path('.'), 'antigravity'), 'Antigravity is not logged in: x', 'setup says it')
raise SystemExit(report([]))
