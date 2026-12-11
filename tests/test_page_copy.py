"""B1060: publish-page inlines a page's local <img> files as data: URIs, so its copy shows them anywhere."""
from __future__ import annotations

import base64
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests._check import FAILED, check  # noqa: E402
from agent_runner import page_copy as PC  # noqa: E402

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==')

tmp = Path(tempfile.mkdtemp(prefix='page-copy-'))
(tmp / 'shots').mkdir()
(tmp / 'shots' / 'a.png').write_bytes(PNG)
(tmp / 'b.png').write_bytes(PNG)
(tmp / 'my shot.png').write_bytes(PNG)
src = tmp / 'page.html'
src.write_text(f'<p><img src="shots/a.png" alt=a><img alt=b src=\'{tmp / "b.png"}\'>'
               '<img src="https://x.test/c.png"><img src="missing.png"><img src="my shot.png"><img src=my%20shot.png></p>', encoding='utf-8')


class Conf:
    def notes(self, *parts):
        p = tmp.joinpath('notes', *parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


PC.C = Conf()
PC.feed_on_harness = lambda: True
dest, url = PC.publish_page('K1', src, publish=lambda f, u: '')
out = dest.read_text(encoding='utf-8')
check('src="shots/a.png"' not in out, 'relative src inlined', out)
check(str(tmp / 'b.png') not in out, 'file path src inlined', out)
check(out.count('src="data:image/png;base64,') == 4, 'two data:image/png images', out)
check('src="https://x.test/c.png"' in out, 'remote src kept', out)
check('src="missing.png"' in out, 'missing file kept as it was', out)
check(url == '/concept/K1', 'local page answer', url)

# B1084: a page whose script builds its pictures' names ('name-size.png', as opentennis K32) gets them too
k = tmp / 'k32'
(k / 'img').mkdir(parents=True)
(k / 'court-640.png').write_bytes(PNG)
(k / 'img' / 'ball-320.png').write_bytes(PNG)
(k / 'page.html').write_text(
    '<img data-b="court"><img data-b="ball"><script>for (const i of document.querySelectorAll("img[data-b]"))'
    ' i.src = (i.dataset.b === "ball" ? "img/" : "") + i.dataset.b + "-" + (i.dataset.b === "ball" ? 320 : 640) + ".png";'
    '</script>', encoding='utf-8')
out2 = PC.inline_images(k / 'page.html').decode('utf-8')
check('"court-640.png": "data:image/png;base64,' in out2, 'a sibling picture the script names is in the copy', out2[:400])
check('"img/ball-320.png": "data:image/png;base64,' in out2, 'and one in a folder the page names', out2[:400])
check(out2.index('<script') < out2.index('<img'), 'the map comes before the page script runs', out2[:300])
plain = PC.inline_images(src).decode('utf-8')
check('__pageImages' not in plain, 'a page with only literal src gets no map', plain[:300])
sys.exit(1 if FAILED else 0)
