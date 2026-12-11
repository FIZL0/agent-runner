"""F710: the run page's links, for the Tools page: GET /page-links gives each address the page opens on (Tailscale https,
the local network, this machine), with a plain label, so the person can copy the one they need."""
from __future__ import annotations

from urllib.parse import urlsplit


def label(url: str) -> str:
    """What a link is for, in the person's words."""
    u = urlsplit(url)
    if u.hostname in ('localhost', '127.0.0.1', '::1'):
        return 'On this machine'
    if u.scheme == 'https':
        return 'From anywhere (Tailscale, https)' if (u.hostname or '').endswith('.ts.net') else 'Over https'
    return 'On the local network'


def labelled(urls: list[str]) -> list[dict]:
    """`urls` as [{'label', 'url'}], each once, in their order."""
    seen, got = set(), []
    for u in urls:
        if u and u not in seen:
            seen.add(u)
            got.append({'label': label(u), 'url': u})
    return got


def links() -> dict:
    """{'ok', 'links': [{'label', 'url'}], 'launches': [...]}: the addresses `status` prints for this run's page
    ([] when none is known), and F771's launch commands."""
    got = _links()
    try:
        from agent_runner.web_tools import launches
        got['launches'] = launches()
    except Exception:  # noqa: BLE001 - no launch list rather than a broken page
        got['launches'] = []
    return got


def _links() -> dict:
    try:
        from agent_runner.web_urls import own_links, shown_links, site_urls, url_file
        us = url_file().read_text(encoding='utf-8').split()
        return {'ok': True, 'links': labelled(shown_links(site_urls(), own_links(us)))}
    except Exception:  # noqa: BLE001 - no links is shown as none, never as a broken page
        return {'ok': True, 'links': []}
