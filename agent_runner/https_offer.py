"""F671: the quiet offer of Tailscale on the run page and Runner Home. Setup never needs Tailscale nor speaks of it;
instead GET /https-offer says whether the page has a Tailscale https link, and the page's Devices view shows one
note, 'View it from anywhere with Tailscale', with how to turn it on, only while there is none."""
from __future__ import annotations

HOW = ('Install Tailscale on this computer and your phone, then set `[run] web_https = true` (Settings, or '
       'runner.toml): the run page then gets an https link you can open from anywhere, and Talk can use the mic.')


HOW_HOME = ('Install Tailscale on this computer and your phone, add `"https": true` to Runner Home\'s `home.json` '
            '(next to `home.token`), then run `agent-runner home install` again: Runner Home then gets an https link.')


def served_links(port: int, token: str, run=None) -> list[str]:
    """B1047a: the Tailscale Serve https links proxying to `port` (e.g. 8771->8770), whatever Tailscale's
    connection state: a machine already served has Tailscale set up, so the install note is not for it."""
    import json
    import shutil
    import subprocess as sp
    from agent_runner.web_urls import serve_https_urls
    if run is None:
        if not shutil.which('tailscale'):
            return []
        run = sp.run
    r = run(['tailscale', 'serve', 'status', '--json'], capture_output=True, text=True, timeout=5)
    return serve_https_urls(json.loads(r.stdout or '{}'), port, token) if r.returncode == 0 else []


def offer(port: int, links=None, how: str = HOW) -> dict:
    """{'ok', 'offer': True while no Tailscale https link reaches the page on `port`, 'how'}.
    `links(port, token)` gives the https links (served_links by default)."""
    if links is None:
        links = served_links
    try:
        got = links(port, 'x')
    except Exception:  # noqa: BLE001 - no link found is the same as none
        got = []
    return {'ok': True, 'offer': not got, 'how': how}
