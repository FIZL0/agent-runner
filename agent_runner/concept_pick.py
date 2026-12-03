"""B981: a concept page's option buttons (its /pick links) in the run page's own copy.

The copy is served sandboxed ('sandbox allow-scripts', and framed with the same sandbox), which opens no new tab,
so a pick link with target=_blank does nothing there. Like `sheet.render(local=True)` does for pick sheets, the
run page's copy opens those links in place: the static target is dropped and a click handler (for links the
page's own script draws) navigates the frame itself. The claude.ai copy is left as it is.
"""
from __future__ import annotations

import re

__all__ = ['local_copy', 'PICK_SCRIPT']

PICK_SCRIPT = ('<script>/* B981: pick links open in place under the sandbox */document.addEventListener("click",'
               'function(e){var a=e.target&&e.target.closest&&e.target.closest("a[href]");'
               'if(!a||!/\\/pick$/.test(new URL(a.href,location.href).pathname))return;'
               'e.preventDefault();location.href=a.href},true);</script>')

_A = re.compile(r'<a\b[^>]*>', re.I)
_PICK = re.compile(r'href\s*=\s*["\'][^"\']*/pick(\?|["\'])', re.I)
_TARGET = re.compile(r'\s+target\s*=\s*["\']?_blank["\']?', re.I)


def _anchor(m: re.Match) -> str:
    tag = m.group(0)
    return _TARGET.sub('', tag) if _PICK.search(tag) else tag


def local_copy(data: bytes) -> bytes:
    """The run page's copy of a concept page: its /pick links open in place."""
    text = _A.sub(_anchor, data.decode('utf-8', 'replace'))
    m = re.search(r'<head[^>]*>', text, re.I)
    at = m.end() if m else 0
    return (text[:at] + PICK_SCRIPT + text[at:]).encode('utf-8')
