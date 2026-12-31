"""F865a: the launcher's links: the localhost link first, the other-devices link under it, and their copy keys."""
from __future__ import annotations

from pathlib import Path


def local_of(row: dict) -> str:
    """The localhost link shown first, when the row has one beside its other-devices link (and not the same)."""
    local = row.get('local') or ''
    return local if local and row.get('link') and local != row['link'] else ''


def link_lines(row: dict, blue, dim, none: str) -> list[str]:
    """The launcher's link lines: localhost on top and 'other devices: LINK' under it, else the one link, else `none`
    dimmed. `blue` and `dim` paint a piece (identity for plain text)."""
    if local := local_of(row):
        return [blue(local), dim('other devices: ') + blue(row['link'])]
    return [blue(row['link']) if row.get('link') else dim(none)]


def copy_keys(row: dict) -> list[tuple[str, str]]:
    """c copies the other-devices link and l the localhost one; with no localhost link, c copies the link."""
    if local_of(row):
        return [('c', 'copy the other-devices link'), ('l', 'copy the localhost link')]
    return [('c', 'copy the link')]


def home_local(root: Path) -> str:
    """The localhost form of the launcher's Home link (Home's /p/KEY/, or the page-only process's); '' for none."""
    from agent_runner import page_only
    from agent_runner.home import site_links
    from agent_runner.web_urls import local_link
    return local_link(site_links(root) or page_only.links(root))


def copy_local(row: dict, copy) -> str:
    """The launcher's l: `copy` the localhost link; what it said, or that there is none."""
    return copy(local_of(row)) if local_of(row) else 'no localhost link to copy'
