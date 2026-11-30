"""The message box's attachments: a preview opens full size (F588), a pasted picture's ref in the words (F587),
a send while an upload runs waits for it (F589).  agent_runner/page/182-send.js, 090-live.logic.js

    python3 tests/test_page_attach.py
"""
from __future__ import annotations

import shutil

from _check import check, eq, report

from agent_runner import web as W
from _web import logic_js


def test_preview_opens():
    page = W.PAGE.read_text(encoding='utf-8')
    for pat, what in [('function attView(', 'a preview opens full size'),
                      ("closest('.atts .att img')", 'a tap on a preview picture opens it'),
                      ("e.key==='Escape'", 'Esc closes it'), ("addEventListener('popstate',pop)", 'Back closes it'),
                      ('.attview{', 'the full-size view is styled')]:
        check(pat in page, what)


def test_send_waits_for_uploads():
    page = W.PAGE.read_text(encoding='utf-8')
    for pat, what in [("toast('Sending once the upload finishes…');sendAfterUploads(key,atts)", 'a send while an upload runs is queued and says so'),
                      ('await Promise.all(atts.map(a=>UPS.get(a))', 'it waits for every upload'),
                      ("if(l.some(a=>a.err))return toast(", 'a failed upload says so and sends nothing (the draft stays)'),
                      ('render(true);up();', 'an upload says it ended once its path or error is set')]:
        check(pat in page, what)
    check("toast('Wait for the attachments to finish uploading')" not in page, 'a send is never refused while an upload runs')

def test_refs():
    if not shutil.which('node'):
        print('  (node missing: skipped)')
        return
    a = {'name': 'image.png', 'ref': True, 'path': '/u/a.png'}
    b = {'name': 'image-2.png', 'ref': True, 'path': '/u/b.png'}
    f = {'name': 'notes.txt', 'path': '/u/n.txt'}
    r = logic_js([['attRefName', 'image.png', []], ['attRefName', 'image.png', ['image.png']],
                  ['attRefName', 'image.png', ['image.png', 'image-2.png']],
                  ['attRefsKept', 'look at [image.png] and [image-2.png]', [a, b, f]],
                  ['attRefsKept', 'look at [image-2.png]', [a, b, f]],
                  ['attPaths', [a, b, f, {'name': 'up.png', 'ref': True}]],
                  ['compose', None, 'look at [image.png] then [image-2.png]', ['[image.png] /u/a.png', '[image-2.png] /u/b.png']]])
    eq(r[:3], ['image.png', 'image-2.png', 'image-3.png'], 'a second pasted picture gets a name of its own')
    eq(len(r[3]), 3, 'refs in the words: every attachment stays')
    eq([x['name'] for x in r[4]], ['image-2.png', 'notes.txt'], 'a deleted ref drops its picture, not a file with no ref')
    eq(r[5], ['[image.png] /u/a.png', '[image-2.png] /u/b.png', '/u/n.txt'], 'each ref is tied to its path; one still uploading is left out')
    eq(r[6], 'look at [image.png] then [image-2.png]\n\nAttached: [image.png] /u/a.png, [image-2.png] /u/b.png',
       'the message keeps the refs where they were typed and names each with its path')


if __name__ == '__main__':
    raise SystemExit(report([test_preview_opens, test_refs, test_send_waits_for_uploads]))
