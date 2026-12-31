"""B179: the run app on a phone's Home Screen: its web app manifest and its icon, for Runner Home (home.py) and a
run's own address (web.py). Both serve them behind the page's token and no-store: the manifest's start_url carries
the token, as the address the person added the app from does."""

from __future__ import annotations

import functools
import json
import math
import re
import struct
import zlib
from urllib.parse import quote, urlencode

MANIFEST = 'manifest.webmanifest'
MANIFEST_TYPE = 'application/manifest+json; charset=utf-8'
ICON_SIZES = (180, 192, 512)  # 180: iOS's apple-touch-icon; 192 and 512: the manifest's
BACK, MARK = (0xc9, 0x64, 0x42), (0xfa, 0xf9, 0xf5)  # web_page.html's light --accent and --bg
RING = (11, 2, -70, 55 / 11, 4)  # web_page.html's favicon in its 32-unit box: radius, half stroke, dash start (deg), dash (rad), dot radius
SCALE = 0.75  # the mark's box over this share of the icon: the phone rounds the corners off the rest


def manifest(name: str, token: str, key: str = '', base: str = './') -> str:
    """The manifest of the app called `name`: its scope is `base` (Runner Home's root, or the run's own), so a move
    between projects stays in it; it opens on project `key`'s run app (Home: its All projects without one). No
    colours: the page's own theme-color follows the theme and the view."""
    t = urlencode({'t': token})
    return json.dumps({
        'name': name, 'short_name': key or name, 'display': 'standalone', 'scope': base,
        'start_url': f'{base}p/{quote(key, safe="")}/?{t}' if key else f'{base}?{t}',
        'icons': [{'src': f'{base}icon-{n}.png?{t}', 'sizes': f'{n}x{n}', 'type': 'image/png'} for n in ICON_SIZES[1:]],
    }, ensure_ascii=False)


def icon_at(path: str) -> bytes | None:
    """The icon served at /icon-N.png, None for another path."""
    m = re.fullmatch(r'/icon-(\d{3})\.png', path)
    return icon(int(m[1])) if m and int(m[1]) in ICON_SIZES else None


def _mark_edge(x: float, y: float) -> float:
    """The distance in units from the 32-unit box's point (x, y) to the favicon's mark's edge, below 0 inside: an open
    ring with round ends and
    a dot, as web_page.html's SVG draws it (y downwards, the dash going clockwise from its start)."""
    r, half, start, dash, dot = RING
    dx, dy = x - 16, y - 16
    dist = math.hypot(dx, dy)
    a = (math.atan2(dy, dx) - math.radians(start)) % math.tau
    if a <= dash:
        d = abs(dist - r) - half
    else:
        ends = (math.radians(start), math.radians(start) + dash)
        d = min(math.hypot(dx - r * math.cos(e), dy - r * math.sin(e)) for e in ends) - half
    return min(d, dist - dot)


@functools.lru_cache(maxsize=len(ICON_SIZES))
def icon(size: int) -> bytes:
    """The app's icon as a PNG: the favicon's ring and dot in the page's background colour on the accent, to the
    edges (the phone rounds the corners)."""
    unit = size * SCALE / 32  # pixels per unit of the mark's box
    off = (size - size * SCALE) / 2
    rows = [bytearray(bytes(BACK) * size) for _ in range(size)]
    for y in range(size):
        for x in range(size):
            u, v = (x + 0.5 - off) / unit, (y + 0.5 - off) / unit
            if 2 < u < 30 and 2 < v < 30 and (c := max(0.0, min(1.0, 0.5 - _mark_edge(u, v) * unit))) > 0:
                rows[y][x * 3:x * 3 + 3] = bytes(round(b + (m - b) * c) for b, m in zip(BACK, MARK))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + bytes(r) for r in rows), 9)) + chunk(b'IEND', b''))
