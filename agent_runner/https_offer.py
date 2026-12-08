"""F671: the quiet offer of Tailscale on the run page and Runner Home. Setup never needs Tailscale nor speaks of it;
instead GET /https-offer says whether the page has a Tailscale https link, and the page's Devices view shows one
note, 'View it from anywhere with Tailscale', with how to turn it on, only while there is none."""
from __future__ import annotations

HOW = ('Install Tailscale on this computer and your phone, then set `[run] web_https = true` (Settings, or '
       'runner.toml): the run page then gets an https link you can open from anywhere, and Talk can use the mic.')


HOW_HOME = ('Install Tailscale on this computer and your phone, add `"https": true` to Runner Home\'s `home.json` '
            '(next to `home.token`), then run `agent-runner home install` again: Runner Home then gets an https link.')


def offer(port: int, links=None, how: str = HOW) -> dict:
    """{'ok', 'offer': True while no Tailscale https link reaches the page on `port`, 'how'}.
    `links(port, token)` gives the https links (web.tailscale_https_urls by default)."""
    if links is None:
        from agent_runner.web import tailscale_https_urls as links
    try:
        got = links(port, 'x')
    except Exception:  # noqa: BLE001 - no link found is the same as none
        got = []
    return {'ok': True, 'offer': not got, 'how': how}
