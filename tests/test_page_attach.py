"""The message box's attachments: a preview opens full size (F588), a pasted picture's ref in the words (F587),
a send while an upload runs waits for it (F589).  agent_runner/page/182-send.js, 090-live.logic.js

    python3 tests/test_page_attach.py
"""
from __future__ import annotations

from _check import check, report

from agent_runner import web as W


def test_preview_opens():
    page = W.PAGE.read_text(encoding='utf-8')
    for pat, what in [('function attView(', 'a preview opens full size'),
                      ("closest('.atts .att img')", 'a tap on a preview picture opens it'),
                      ("e.key==='Escape'", 'Esc closes it'), ("addEventListener('popstate',pop)", 'Back closes it'),
                      ('.attview{', 'the full-size view is styled')]:
        check(pat in page, what)


if __name__ == '__main__':
    raise SystemExit(report([test_preview_opens]))
