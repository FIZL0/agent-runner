"""F643: `run shot <url-or-file> [--width 390] [--dark] [--out FILE]`: a headless chromium screenshot of a page
(the demo project's or the live run page) at a phone or desk width, and whether the page overflows sideways.

So a check like "390px and 1280px look right" is run on this machine, not skipped. Standard library only: the
overflow is measured by a copy of the page with a small script added, read back through chromium's --dump-dom."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

BROWSERS = ('chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'chrome')
MARK = 'data-shot-overflow'
PROBE = """<script>
addEventListener('load', function () { setTimeout(function () {
  var w = innerWidth, d = document.documentElement, out = [];
  document.querySelectorAll('body *').forEach(function (e) {
    var r = e.getBoundingClientRect();
    if (r.width && r.right > w + 1 && out.length < 8)
      out.push((e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') +
                (typeof e.className == 'string' && e.className ? '.' + e.className.trim().split(/\\s+/).join('.') : '')) +
               ' ' + Math.round(r.right) + 'px');
  });
  d.setAttribute('""" + MARK + """', d.scrollWidth + '|' + w + '|' + out.join(';'));
}, 50); });
</script>"""


def browser() -> str | None:
    """The headless browser this machine has, or None."""
    for name in BROWSERS:
        if path := shutil.which(name):
            return path
    return None


def url_of(where: str) -> str:
    if re.match(r'^[a-z]+://', where):
        return where
    return 'file://' + os.path.abspath(where)


def read_page(url: str) -> str:
    with urllib.request.urlopen(url, timeout=20) as r:  # noqa: S310 - the page the agent names
        return r.read().decode('utf-8', 'replace')


def probe_html(html: str, url: str) -> str:
    """The page with a <base> (so its parts still load) and the overflow probe added."""
    base = f'<base href="{url}">'
    html = re.sub(r'(?i)(<head[^>]*>)', lambda m: m.group(1) + base, html, count=1) if re.search(r'(?i)<head', html) \
        else base + html
    return re.sub(r'(?i)</body>', lambda m: PROBE + m.group(0), html, count=1) if re.search(r'(?i)</body>', html) \
        else html + PROBE


def flags(width: int, height: int, dark: bool) -> list[str]:
    f = ['--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', f'--window-size={width},{height}',
         '--virtual-time-budget=3000']
    if dark:
        f += ['--force-dark-mode', '--blink-settings=preferredColorScheme=0']
    return f


def parse(dom: str) -> tuple[int, int, list[str]] | None:
    m = re.search(MARK + r'="(\d+)\|(\d+)\|([^"]*)"', dom)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), [x for x in m.group(3).split(';') if x]


def measure(url: str, width: int, dark: bool = False, exe: str | None = None) -> tuple[int, int, list[str]] | None:
    """(the page's scroll width, the window width, the elements past the right edge), or None if unread."""
    exe = exe or browser()
    with tempfile.TemporaryDirectory() as tmp:
        page = os.path.join(tmp, 'probe.html')
        with open(page, 'w', encoding='utf-8') as fh:
            fh.write(probe_html(read_page(url), url))
        p = subprocess.run([exe, *flags(width, 900, dark), f'--user-data-dir={tmp}/prof', '--dump-dom',
                            'file://' + page], capture_output=True, text=True, timeout=120)
    return parse(p.stdout)


def screenshot(url: str, out: str, width: int, height: int, dark: bool = False, exe: str | None = None) -> bool:
    exe = exe or browser()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([exe, *flags(width, height, dark), f'--user-data-dir={tmp}/prof',
                        f'--screenshot={os.path.abspath(out)}', url], capture_output=True, timeout=120)
    return os.path.exists(out)


USAGE = 'run shot <url-or-file> [--width 390] [--height 900] [--dark] [--out FILE]'


def cmd_shot(argv: list[str]) -> int:
    """Prints where the screenshot is and `overflow: none` or what sticks out; exit 1 on overflow."""
    where, width, height, dark, out = None, 390, 900, False, None
    it = iter(argv)
    try:
        for a in it:
            if a == '--width':
                width = int(next(it))
            elif a == '--height':
                height = int(next(it))
            elif a == '--dark':
                dark = True
            elif a == '--out':
                out = next(it)
            elif a in ('-h', '--help'):
                print(USAGE)
                return 0
            elif where is None and not a.startswith('-'):
                where = a
            else:
                raise ValueError(a)
    except (StopIteration, ValueError):
        print(USAGE, file=sys.stderr)
        return 2
    if where is None:
        print(USAGE, file=sys.stderr)
        return 2
    exe = browser()
    if not exe:
        print('shot: no chromium or chrome on this machine (install chromium)', file=sys.stderr)
        return 3
    url = url_of(where)
    out = out or os.path.join(tempfile.gettempdir(), f'shot-{width}{"-dark" if dark else ""}.png')
    if screenshot(url, out, width, height, dark, exe):
        print(f'screenshot: {out} ({width}x{height}{", dark" if dark else ""})')
    else:
        print('screenshot: not taken', file=sys.stderr)
        return 1
    try:
        got = measure(url, width, dark, exe)
    except (OSError, subprocess.SubprocessError) as e:
        print(f'overflow: not measured ({e})', file=sys.stderr)
        return 1
    if got is None:
        print('overflow: not measured (the page did not finish loading)', file=sys.stderr)
        return 1
    scroll, win, past = got
    if scroll <= win and not past:
        print(f'overflow: none (page {scroll}px in {win}px)')
        return 0
    print(f'overflow: page {scroll}px wide in a {win}px window')
    for p in past:
        print(f'  past the edge: {p}')
    return 1
