"""B1047b: the Tailscale note's action instead of prose. Which state this computer is in (not installed,
installed but not logged in, logged in with no Serve link, served) and the one action the note offers for it:
an Install button for this OS, a 'Turn on https' button that runs Tailscale Serve, or nothing."""
from __future__ import annotations

import json
import platform
import shutil
import subprocess as sp

DOWNLOAD = 'https://tailscale.com/download'

INSTALL_CMD = {'Linux': 'curl -fsSL https://tailscale.com/install.sh | sh',
               'Darwin': 'brew install --cask tailscale',
               'Windows': 'winget install tailscale.tailscale'}

DOWNLOAD_PAGE = {'Linux': '/linux', 'Darwin': '/mac', 'Windows': '/windows'}  # Tailscale's page for this computer's OS


def serve_cmd(port: int) -> list[str]:
    """The Tailscale Serve command giving the page on `port` an https link."""
    return ['tailscale', 'serve', '--bg', str(port)]


def state(port: int, which=shutil.which, run=sp.run, links=None) -> str:
    """'missing', 'logged-out', 'unserved' or 'served'."""
    if not which('tailscale'):
        return 'missing'
    if links is None:
        from agent_runner.https_offer import served_links
        links = lambda p, t: served_links(p, t, run=run)  # noqa: E731
    try:
        if links(port, 'x'):
            return 'served'
    except Exception:  # noqa: BLE001 - no link found is the same as none
        pass
    try:
        r = run(['tailscale', 'status', '--json'], capture_output=True, text=True, timeout=5)
        running = json.loads(r.stdout or '{}').get('BackendState') == 'Running'
    except Exception:  # noqa: BLE001
        running = False
    return 'unserved' if running else 'logged-out'


def action_for(st: str, port: int, os_name: str | None = None) -> dict | None:
    """The note's one action for state `st`: {'kind', 'label', 'link'?, 'cmd'?}, None when served."""
    os_name = os_name or platform.system()
    if st == 'missing':
        return {'kind': 'install', 'label': 'Install Tailscale', 'link': DOWNLOAD + DOWNLOAD_PAGE.get(os_name, ''),
                'cmd': INSTALL_CMD.get(os_name, ''), 'text': 'Install it on this computer and your phone.'}
    if st == 'logged-out':
        return {'kind': 'login', 'label': 'Log in to Tailscale',
                'cmd': 'sudo tailscale up' if os_name == 'Linux' else 'tailscale up',
                'text': 'Tailscale is installed but not logged in: log in, then come back here.'}
    if st == 'unserved':
        return {'kind': 'serve', 'label': 'Turn on https', 'cmd': ' '.join(serve_cmd(port)),
                'text': 'Tailscale is on: give this page an https link you can open from anywhere.'}
    return None


def offer_actions(port: int, **kw) -> dict:
    """GET /https-offer's answer: {'ok', 'offer', 'state', 'action'}."""
    os_name = kw.pop('os_name', None)
    st = state(port, **kw)
    return {'ok': True, 'offer': st != 'served', 'state': st, 'action': action_for(st, port, os_name)}


def turn_on(port: int, run=sp.run) -> dict:
    """POST /https-offer/on: run Tailscale Serve for `port`; on failure the error and the command to copy."""
    cmd = serve_cmd(port)
    try:
        r = run(cmd, capture_output=True, text=True, timeout=20)
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'error': str(e), 'cmd': ' '.join(cmd)}
    if r.returncode == 0:
        return {'ok': True}
    return {'ok': False, 'error': (r.stderr or r.stdout or '').strip()[-300:], 'cmd': 'sudo ' + ' '.join(cmd)}
