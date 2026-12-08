#!/usr/bin/env python3
"""C56: the run page model: a concept item framed on its card.

    python3 tests/test_ui_model_concept.py
"""
from __future__ import annotations
import datetime as dt
import json
from pathlib import Path
from unittest import mock
from _check import check, eq, report
from agent_runner import state as S  # noqa: E402
from agent_runner import ui_model as U  # noqa: E402
from _ui_model import in_tmp,TODO, NOW, fake_run, ran_by, chat, said  # noqa: E402


def test_concept_frame_f463(tmp: Path) -> None:
    """F463: a concept item carries the path of the run page's own copy of its options page, and its card frames it."""
    copy = tmp / 'K20.html'
    copy.write_text('<h1>Menu</h1><h2>Tabs</h2>', encoding='utf-8')
    eq(U.concept_frame({'label': 'CONCEPT', 'id': 'F462', 'concept': 'K20', 'copy': str(copy)}), 'concept/K20', 'its page path')
    with mock.patch.object(U, 'concept_copy', lambda k: str(copy) if k == 'K20' else ''):
        eq(U.concept_frame({'label': 'CONCEPT', 'id': 'F462', 'concept': 'K20'}), 'concept/K20', 'found by its K id')
        eq(U.concept_frame({'label': 'CONCEPT', 'id': 'F9', 'concept': 'K9'}), '', 'no copy: no frame')
        eq(U.concept_frame({'label': 'DECIDE', 'id': 'F462', 'concept': 'K20'}), '', 'not a concept: no frame')
        rows, _ = U.needs_rows([('CONCEPT', 'F462', 'K20', 'pick one', '', 'T', False)], dt.datetime.now())
        eq(rows[0].get('frame'), 'concept/K20', 'the snapshot row carries it')
    import subprocess
    from agent_runner import web as W
    PAGE_TEXT = W.PAGE.read_text(encoding='utf-8')
    fn = 'function conceptFrame(' + PAGE_TEXT.split('function conceptFrame(', 1)[1].split('\n/*', 1)[0]
    js = ("const S={frameFull:{}},I={ext:''},T='tok',esc=s=>String(s),tq=p=>p+'?t='+T;" + fn +
          ";console.log(JSON.stringify([conceptFrame({id:'F462',title:'Menu',frame:'concept/K20',url:'https://claude.ai/x'}),"
          "conceptFrame({id:'F1'}),(S.frameFull.F462=true,conceptFrame({id:'F462',frame:'concept/K20'}))]))")
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, 'node runs conceptFrame', r.stderr[-500:])
    card, none, full = json.loads(r.stdout)
    for want in ('<iframe src="concept/K20?t=tok"', 'sandbox="allow-scripts"', 'loading="lazy"', 'data-framepage="F462"',
                 'cframe strip', 'aria-label="Open the options page full screen"'):
        check(want in card, f'the card frames it as a strip: {want}', card)
    check('claude.ai' not in card and 'Expand' not in card, 'no view buttons on the strip (F605)', card)
    eq(none, '', 'no page: no frame')


def test_concept_opened_f197a(tmp: Path) -> None:
    """F197a: a concept row is New until its details popup is opened (the `concept_opened` action, the row's version),
    Updated after `plan concept-updated`, and cleared again by the next opening, on any device."""
    from agent_runner import concept_news
    fake_run(tmp)
    row = lambda: U.snapshot(up=True, now=NOW, links={})['concepts'][0]  # noqa: E731
    first = row()
    eq((first['concept'], first['news']), ('K5', 'new'), 'never opened: New')
    eq(U.act('concept_opened', concept='K5', version=first['version'])['ok'], True, 'the popup opened on one device')
    eq(row()['news'], '', 'opened: neither New nor Updated')
    concept_news.updated(S.C, 'K5', 'a fourth option')
    now = row()
    eq((now['news'], now['news_words']), ('updated', 'a fourth option'), 'updated after: Updated, with its words')
    eq(U.act('concept_opened', concept='K5', version=first['version'])['ok'], True, 'a stale popup on another device')
    eq(row()['news'], 'updated', 'an older version opened clears nothing newer')
    U.act('concept_opened', concept='K5', version=now['version'])
    eq(row()['news'], '', 'opened again: cleared for every device')
    eq(U.act('concept_opened', concept='../x', version='1')['ok'], False, 'a bad id is refused')


def test_page_frame_any_label_b1018(tmp: Path) -> None:
    """B1018, B1029: any Needs you item whose url (or words) points at a page with a local copy frames that copy:
    a CONFIRM with a claude.ai url, a BLOCKED 'waiting for your OK on .../concept/<ID>?t=…' whose <ID>.url is relative."""
    fake_run(tmp)
    d = S.C.notes('concepts', 'x').parent
    d.mkdir(parents=True, exist_ok=True)
    (d / 'chat1600bbdd7.html').write_text('<h1>Work</h1><h2>A · One</h2><h2>B · Two</h2>', encoding='utf-8')
    (d / 'chat1600bbdd7.url').write_text('/concept/chat1600bbdd7', encoding='utf-8')
    (d / 'chat99.html').write_text('<h1>Before/after</h1>', encoding='utf-8')
    (d / 'chat99.url').write_text('https://claude.ai/public/artifacts/abc', encoding='utf-8')
    eq(U.concept_frame({'label': 'CONFIRM', 'id': 'B967', 'url': 'https://claude.ai/public/artifacts/abc'}),
       'concept/chat99', 'CONFIRM with a published page: framed')
    eq(U.concept_frame({'label': 'BLOCKED', 'id': 'F686', 'url': 'https://h.ts.net:8771/p/agent-runner/concept/chat1600bbdd7?t=x'}),
       'concept/chat1600bbdd7', 'a run page url: matched by its path tail')
    eq(U.concept_frame({'label': 'BLOCKED', 'id': 'F686', 'url': '',
                        'what': 'waiting for your OK on https://h.ts.net:8771/p/agent-runner/concept/chat1600bbdd7?t=x'}),
       'concept/chat1600bbdd7', 'a url in its words')
    css = (Path(U.__file__).parent / 'page' / '189-lazy.css').read_text(encoding='utf-8')
    check('.need [role="group"]::before{content:none}' in css, 'no [h/l] key hint inside a Needs you card (B979)')
    eq(U.concept_frame({'label': 'CONFIRM', 'id': 'B1', 'url': 'https://claude.ai/public/artifacts/zzz'}), '', 'no copy: no frame')
    eq(U.concept_frame({'label': 'BLOCKED', 'id': 'B2', 'url': 'https://x/concept/nothere'}), '', 'no such copy: no frame')


def test_caption_options_b1032(tmp: Path) -> None:
    """B1032: K45's page names its options in captions (A ·, B ·, C ·) and has h2 headings ('What each does', 'Pick
    one'): the options are the captions only, never a page heading."""
    html = (Path(__file__).parent / 'data' / 'k45_concept_page.html').read_text(encoding='utf-8')
    opts = U.concept_page(html)['options']
    eq([U.option_letter(o['name']) for o in opts], ['A', 'B', 'C'], 'options A, B, C only')
    eq([o['rec'] for o in opts], [True, False, False], 'A is the recommended one')
    check(not any('o=A' in t or 'Build A' in t for t in opts[2]['body']), "C's body stops at the page's headings", opts[2]['body'])
    bare = '<h1>X</h1><h2>What each does</h2><p>a</p><h2>In every option</h2><h2>Pick one</h2>'
    eq(U.concept_page(bare)['options'], [], 'no captions: page headings are still no options')


def test_concept_copy_by_url_b1040(tmp: Path) -> None:
    """B1040: a CONCEPT item whose K id has no copy (filed from a chat with its run page link) frames the copy its
    url points at, and its option rows carry that page's option names."""
    fake_run(tmp)
    d = S.C.notes('concepts', 'x').parent
    d.mkdir(parents=True, exist_ok=True)
    (d / 'chat1814aef45.html').write_text('<h1>Needs you</h1><h2>A · The old expand</h2><p>one</p>'
                                          '<h2>B · Expand plus page (recommended)</h2><p>two</p><h2>C · Two columns</h2><p>three</p>',
                                          encoding='utf-8')
    (d / 'chat1814aef45.url').write_text('/concept/chat1814aef45\n', encoding='utf-8')
    url = 'https://h.ts.net:8771/p/agent-runner/concept/chat1814aef45?t=x'
    eq(U.concept_frame({'label': 'CONCEPT', 'id': 'F702', 'concept': 'K48', 'url': url}), 'concept/chat1814aef45',
       'no K48 copy: the url\'s copy is framed')
    rows, _ = U.needs_rows([('CONCEPT', 'F702', 'K48', f'waiting for your OK on {url}', url, 'T', False)], dt.datetime.now())
    eq(rows[0].get('frame'), 'concept/chat1814aef45', 'the snapshot row frames it')
    names = [r['name'] for r in rows[0].get('rows') or []]
    check(len(names) == 3 and 'old expand' in names[0], 'the option rows carry names', rows[0])


if __name__ == '__main__':
    raise SystemExit(report([in_tmp(test_concept_copy_by_url_b1040), in_tmp(test_caption_options_b1032), in_tmp(test_page_frame_any_label_b1018), in_tmp(test_concept_frame_f463), in_tmp(test_concept_opened_f197a)]))
