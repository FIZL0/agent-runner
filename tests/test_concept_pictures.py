"""B1119: a concept page filed or updated with --file keeps every picture beside it (img src, srcset, CSS url(),
SVG <image href>), SVG as well as PNG, in the run's copy served at /concept/<ID>; a missing one is named."""
from __future__ import annotations

import base64
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests._check import FAILED, check  # noqa: E402
from agent_runner import concept_news, page_copy as PC  # noqa: E402

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==')
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4"/></svg>'

tmp = Path(tempfile.mkdtemp(prefix='concept-pics-'))
(tmp / 'Business.svg').write_bytes(SVG)
(tmp / 'before.png').write_bytes(PNG)
page = tmp / 'page.html'
page.write_text('<img src="Business.svg"><img src=before.png>'
                '<img srcset="before.png 1x, Business.svg 2x" alt=s>'
                '<div style="background:url(Business.svg)"></div><style>.a{background:url(\'before.png\')}'
                '.b{background:url(https://x.test/r.png)}</style>'
                '<svg><image href="before.png"/></svg><img src="gone.png">', encoding='utf-8')

out = PC.inline_images(page).decode('utf-8')
for ref in ('"Business.svg"', 'src=before.png', 'before.png 1x', 'Business.svg 2x', 'url(Business.svg)',
            "url('before.png')", 'href="before.png"'):
    check(ref not in out, f'{ref} inlined', out)
check('data:image/svg+xml;base64,' in out, 'the SVG is a data: URI', out)
check(out.count('data:image/png;base64,') == 4, 'four PNG uses inlined', out)
check('url(https://x.test/r.png)' in out, 'a remote url() kept', out)
check('url(data:image/svg+xml;base64,' in out, 'url() unquoted, so a style="…" attribute stays whole', out)
check(PC.missing_images(page) == ['gone.png'], 'the missing picture is named', PC.missing_images(page))


class Conf:
    def notes(self, *parts):
        p = tmp.joinpath('notes', *parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


concept_news.updated(Conf(), 'K20', 'new icons', str(page))
copy = (tmp / 'notes' / 'concepts' / 'K20.html').read_text(encoding='utf-8')
check('src="Business.svg"' not in copy and 'data:image/svg+xml' in copy, 'concept-updated --file inlines too', copy[:300])
sys.exit(1 if FAILED else 0)
