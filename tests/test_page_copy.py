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
sys.exit(1 if FAILED else 0)
