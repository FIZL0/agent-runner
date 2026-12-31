#!/usr/bin/env python3
"""F473: lazyrunner, the run page's keyboard-first layout, and its UI settings (themes).

    python3 tests/test_lazy.py        (no network; under a second)

The hard rule: lazyrunner is only a CSS layout and a key layer over the page's own sidebar and views, so the
Standard and Lazyrunner layouts always show the same panels. These checks fail when they could differ.
"""
from __future__ import annotations

import json
import re
import subprocess
import shutil
from pathlib import Path

from _check import check, eq, has, report

from agent_runner import theme  # noqa: E402
from agent_runner import web as W  # noqa: E402

PAGE = Path(W.__file__).with_name('page')
JS = ''.join((PAGE / n).read_text(encoding='utf-8') for n in ('189-lazy.js', '189-lazybar.js', '189-lazyrun.js'))
CSS = (PAGE / '189-lazy.css').read_text(encoding='utf-8')


def nav_views() -> list[str]:
    text = (PAGE / '030-shared.logic.js').read_text(encoding='utf-8')
    m = re.search(r"const NAV=(\[.*?\]\]);", text)
    return [v for v, _ in json.loads(m.group(1).replace("'", '"'))]


def lazy_panels() -> list[tuple[str, str]]:
    m = re.search(r"const LAZY_PANELS=(\[.*?\]\]);", JS, re.S)
    return [(k, v) for k, v, _ in json.loads(m.group(1).replace("'", '"'))]


def test_panel_sets_match():
    nav, panels = nav_views(), lazy_panels()
    eq([k for k, _ in panels], ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'], 'F814: ten panels, keys 1 to 9 and 0')
    eq(dict(panels).get('5'), 'concepts', 'F841: 5 lands on Concepts')
    eq([v for _, v in panels][:9], ['home', 'plan', 'needs', 'review', 'concepts', 'goals', 'tools', 'settings', 'sessions'], 'F841: the numbers follow the sidebar, Chats last')
    has(JS, r"c:'sessions'\}", 'F841: c opens the Chats panel')
    has(CSS, r"\[data-chatsfold\]::before\{content:'\[c\]'", 'F841: Chats shows its letter [c]')
    side = (PAGE / '040-chats.js').read_text(encoding='utf-8')
    has(side, r"navOf\(LAZY_NAV\)[^\n]*\$\{chatsPart\}<div class=\"shead\">Agents working", 'F841: Chats sits after the Lazyrunner nav (Settings), at the bottom')
    eq(dict(panels).get('0'), 'projects', 'F814: 0 lands on All projects')
    eq(dict(panels).get('3'), 'needs', 'F841: Needs you has its own key, 3')
    has(JS, r"if\(p\[1\]==='projects'\)\{if\(atAll\(\)\)focusSide\('\[data-alltab\]'\);else goUp\(false,true\)",
        'B913: 7 goes up to All projects, the Overview and Devices')
    has(CSS, r"\.ni\[data-view=\"concepts\"\]::before\{content:'\[X\]'", 'F841: Concepts shows its letter [X]')
    has(CSS, r"\.ni\.allp\[data-up\]::after\{content:'\[A\]'", 'F814: All projects shows its letter [A]')
    has(JS, r"LAZY_LETTERS=\{H:'home'", 'F814: H opens Home')
    for _, v in panels:
        check(v in ('sessions', 'projects') or v in nav, f'F473: panel {v} is a view the Standard sidebar has', f'NAV: {nav}')
    # the layout only places the sidebar's rows: it hides none of them, so both layouts have the same panels
    for rule in re.findall(r'([^{}]+)\{([^{}]*)\}', CSS):
        sel, body = rule
        if re.search(r'display:none|visibility:hidden|opacity:0(?![.\d])|(max-)?height:0(?![.\d])|(?<!overflow-x:)clip', body):  # B1176: a sideways clip hides no row
            check('sidein' not in sel and '.ni' not in sel and 'data-view' not in sel and 'thread' not in sel,
                  f'F473: lazyrunner hides no panel ({sel.strip()})', body)
    for _, v in panels:
        if v not in ('sessions', 'projects'):
            has(CSS, rf'\.ni\[data-view="{v}"\]', f'F473: the layout numbers panel {v}')
    # the other way: every view of the Standard sidebar stays in Lazyrunner's (the CSS above hides none) and the key
    # layer opens views only by pressing the sidebar's own [data-view] buttons
    for v in nav:
        check(f'.ni[data-view="{v}"]{{display' not in CSS, f'F473: Lazyrunner keeps the Standard sidebar\'s {v}')
    has(JS, r'querySelector\(`\[data-view="\$\{p\[1\]\}"\]`\)', 'F473: a panel key presses the sidebar\'s own button')
    # no view, panel or renderer of its own: no *HTML function, no new view, no body or sidebar drawn
    check(not re.search(r'function \w*HTML|S\.view=|\$\(\'(body|sidein|side)\'\)\.innerHTML|setHTML\(', JS),
          'F473: lazyrunner draws no view or panel of its own')


def test_run_keys():
    from agent_runner import ui_model as C
    m = re.search(r"const LAZY_RUN_KEYS=(\[.*?\]);", JS)
    keys = json.loads(m.group(1).replace("'", '"'))
    tui = {c['tui'] for c in C.RUN_CONTROLS if c['where'] == 'run'}
    for k in keys:
        check(k in tui, f'F484a: run key {k} is a run control\'s terminal UI key')
    has(JS, r"controlsOf\('run'\)\.find\(c=>c\.tui===k\)", 'F484a: the keys sheet reads the run controls list')


def test_themes_css():
    css = theme.page_css()
    for n in theme.NAMES:
        has(css, rf':root\[data-ui="{n}"\]\{{--bg:#[0-9a-fA-F]{{6}};', f'F473: theme {n} as the page\'s colours')
    has(css, r'data-ui="light"\][^}]*color-scheme:light', 'F473: the light theme says light')
    page = W.page_html().decode('utf-8')
    check('/*UI_THEMES*/' not in page and ':root[data-ui="ryha"]' in page, 'F473: the page is served with the themes')
    check('id="keybar"' in page, 'F473: the page has the key bar')
    for name, _ in re.findall(r"\['(\w*)','([^']*)'\]", JS.split('const UI_THEMES=')[1].split(';')[0]):
        check(name == '' or name in theme.NAMES, f'F473: the picker\'s theme {name!r} is theme.py\'s')
    check("['','Standard']" in JS, 'FIX1: the picker labels the Standard theme plainly Standard')


def test_js_parses():
    if not shutil.which('node'):
        return
    r = subprocess.run(['node', '--check', str(PAGE / '189-lazy.js')], capture_output=True, text=True)
    check(r.returncode == 0, 'F473: 189-lazy.js parses', r.stderr)


def test_jk_previews_chat():
    move = JS.split('function lazyMove(')[1].split('\n}')[0]
    check('lazyKeepRow(t)' in move, 'FIX2: j/k on a chat row previews it and keeps the focus on the row')
    keep = JS.split('function lazyKeepRow(')[1].split('\n}')[0]
    m = re.search(r'setTimeout\(back,(\d+)\)', keep)
    send = (PAGE / '182-send.js').read_text(encoding='utf-8')
    o = re.search(r"\[data-in\]'\)\?\.focus\(\{preventScroll:true\}\),(\d+)\)", send)
    check(bool(m and o) and int(m.group(1)) > int(o.group(1)),
          'FIX2: the row takes the focus back after open() hands it to the chat box')
    has(JS, r"l:\(\)=>\{if\(inSide\)document\.activeElement\.click\(\)", 'FIX2: l (and Enter) enter the chat')


def test_page_mode():
    has(JS, r"LAZY_PAGES=\['tools','settings'\]", 'FIX3: Tools and Settings have a page mode')
    has(JS, r"k==='Enter'&&LAZY_PAGES\.includes\(pv\)", 'FIX3: Enter on the panel goes into its page')
    keys = JS.split('function lazyPageKey(')[1].split('\n}')[0]
    for k in ('j:', 'k:', 'Tab:', 'h:', 'l:', 'Escape:', 'i:', 'Enter:', "' ':"):
        check(k in keys, f'FIX3: page key {k} handled')
    check("if(k!=='Escape')return false;LZ.typing=false" in keys, 'FIX3: Esc stops typing, a second Esc leaves')
    ctls = JS.split('const lazyCtls=')[1].split(';')[0]
    for sel in ('button', 'input', 'select', 'textarea'):
        check(sel in ctls, f'FIX3: j/k reach every {sel}')
    has(JS, r"lazyInsert=\(\)=>typingIn\(document\.activeElement\)&&\(!LZ\.page\|\|LZ\.typing",
        'FIX3: a highlighted field is not typed in until i or Enter')
    has(JS, r"if\(LZ\.page\)return LZ\.typing\?'typing':'page'", 'FIX3: the key bar shows the page keys')
    check(shutil.which('node') is None or subprocess.run(['node', '--check', str(PAGE / '189-lazy.js')]).returncode == 0,
          'FIX3: parses')


def test_all_projects():
    rows = JS.split('const lazyAllRows=')[1].split(';')[0]
    for sel in ('[data-alltab]', 'a.prow[data-pkey]', '.pname[data-pkey]'):
        check(sel in rows, f'FIX4: j/k on All projects reach {sel}')
    has(JS, r"lazyRows=\(\)=>\(atAll\(\)\?lazyAllRows\(\)", 'FIX4: j/k walk the projects on All projects')
    keys = JS.split('function lazyAllKey(')[1].split('\n}')[0]
    for k in ("k==='Enter'||k==='l'", "k==='h'", "k==='j'||k==='k'"):
        check(k in keys, f'FIX4: All projects key {k}')
    has(JS, r"if\(atAll\(\)&&lazyAllKey\(k\)\)", 'FIX4: the keys work on the Overview and Devices')
    has(JS, r"if\(atAll\(\)\)return 'all'", 'FIX4: the key bar shows the All projects keys')


def test_key_bar_one_line():
    bar = JS.split('const LAZY_BAR={')[1].split('};')[0]
    ctxs = dict(re.findall(r"(\w+):\[(.*?)\]\](?:,|$)", bar, re.S))
    eq(sorted(ctxs), sorted(['all', 'page', 'typing', 'insert', 'list', 'chat', 'main']), 'FIX5: a bar per context')
    for c, body in ctxs.items():
        pairs = re.findall(r"\['([^']*)','([^']*)'\]", body + ']')
        # at 1280px the monospace bar (~7.2px a character) holds ~170 characters; keep well inside one line
        width = 8 + sum(len(k) + len(w) + 3 for k, w in pairs)
        check(width <= 120, f'FIX5: the {c} bar fits one line at 1280px', width)
        for k, w in pairs:
            check(len(w.split()) <= 2, f'FIX5: {c} label "{w}" is 1-2 words')
        if c not in ('typing', 'insert'):
            check(pairs[-1] == ('?', 'all keys'), f'FIX5: the {c} bar ends with ? all keys')
    check("['j/k'," in bar, 'FIX5: j/k in the bar')
    # B1064: J/K reorders only a focused Plans row; in the sidebar ('list') it does nothing, so its bar leaves it out
    check("['J/K'," not in ctxs['list'], 'B1064: the list bar has no J/K', ctxs['list'])
    check("['J K'," in JS.split('const LAZY_ROW_KEYS=')[1].split('];')[0], 'B1064: the ? sheet keeps J K')
    has(JS, r"function lazyBarContext\(\)", 'FIX5: the bar picks the keys of where the focus is')
    rule = CSS.split('.keybar{')[1].split('}')[0]
    check('white-space:nowrap' in rule and 'overflow:hidden' in rule, 'FIX5: the bar never wraps, it clips')
    check('text-overflow:ellipsis' in rule, 'F550: what does not fit ends in an ellipsis')
    # F550: the long words stay in the ? keys sheet, not in the bar
    for full in ('move, or scroll the main pane', 'previous or next tab; h on the first goes back', 'type in the box (insert mode)'):
        check(full in JS.split('const LAZY_KEYS=')[1].split('];\n')[0], f'F550: the keys sheet keeps "{full}"')
        check(full not in bar, f'F550: the bar has not "{full}"')


def test_switch_keeps_normal():
    # B894: open() focuses the chat box on a chat switch; in lazyrunner only i, a click or Tab may keep it there
    blk = JS.split('B894:')[1]
    check("t.matches('[data-in]')" in blk and 't.blur()' in blk, 'B894: an unasked focus of the chat box is handed back')
    check("addEventListener('pointerdown'" in blk and "lazyKey(e)==='i'" in blk and "e.key==='Tab'" in blk,
          'B894: i, a click or Tab are asking to type')
    check('lazyOn()' in blk, 'B894: only in the lazyrunner layout')


def test_run_keys_work_only():
    # FIX6: the run keys and R fire only on the Work page (view 'plan'); elsewhere a toast says where they work
    has(JS, r"const lazyOnWork=\(\)=>'plan'===S\.view&&!S\.thread;", 'FIX6: the Work page is view plan with no chat shown')
    run = JS.split('function lazyRunKey(k){')[1]
    check(run.strip().startswith("if(!lazyOnWork())return toast(`${k}: on the Work page`)"),
          'FIX6: a run key off the Work page only shows a toast')
    has(JS, r"R:\(\)=>!lazyOnWork\(\)\?toast\('R: on the Work page'\)", 'FIX6: R off the Work page only shows a toast')
    has(JS, r"lazyOnWork\(\)\?lazyRunKeys\(\):\[\]", 'FIX6: the ? sheet lists the run keys only on the Work page')

def test_terminal_follows_theme():
    # FIX7: a UI theme reaches every session terminal: its xterm theme comes from the page's CSS variables, live
    blk = JS.split('FIX7:')[1]
    check("attributeFilter:['data-ui']" in blk, 'FIX7: a theme change paints the terminals again, no reload')
    own = (PAGE / '189-lazy.js').read_text(encoding='utf-8')
    used = set(re.findall(r"v\('(\w+)'\)", own))
    check(used and used <= set(theme.PAGE_VARS), f'FIX7: every colour the terminal takes is set by each theme: {used - set(theme.PAGE_VARS)}')
    if not shutil.which('node'):
        return
    own = (PAGE / '189-lazy.js').read_text(encoding='utf-8')
    src = own[own.index('function uiTermTheme'):]
    js = '''
const vars={bg:'#000001',fg:'#eeeeee',bubble:'#222222',bad:'#ff0000',ok:'#00ff00',warn:'#ffff00',kblue:'#0000ff',
  kpurple:'#ff00ff',kteal:'#00ffff',muted:'#777777',accent2:'#ee0000',kindigo:'#5555ff'};
const root={dataset:{ui:'ryha'}};
const frameRoot={style:{p:{},setProperty(k,v){this.p[k]=v}}};
const w={term:{options:{theme:{background:'#111111'}}},document:{documentElement:frameRoot},
  arLook(){this.term.options.theme={background:'#111111'};frameRoot.style.p['--ar-bg']='#111111'}};
const frames=[{contentWindow:w}];
var document={documentElement:root,querySelectorAll:()=>frames};
function getComputedStyle(){return {getPropertyValue:k=>vars[k.slice(2)]||''}}
function setInterval(){}
var window={};
''' + src + '''
uiTermsAgain();
const t=w.term.options.theme, out=[t.background,t.foreground,t.red,frameRoot.style.p['--ar-bg']];
w.arLook();out.push(w.term.options.theme.background);
delete root.dataset.ui;uiTermsAgain();out.push(w.term.options.theme.background);
console.log(JSON.stringify(out));
'''
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    eq(r.stdout.strip(), json.dumps(['#000001', '#eeeeee', '#ff0000', '#000001', '#000001', '#111111']).replace(' ', ''),
       'FIX7: themed, the terminal takes the page colours, keeps them after arLook, and Standard gives its own back ' + r.stderr)


BAR_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
uiSet('layout','lazy');takeSnap(JSON.parse(JSON.stringify(FAKE)));render(true);await wait();
S.thread='c1';render(true);await wait(300);keyBarDraw();const k=$('keybar');
out.ctx=lazyBarContext();out.hidden=k.hidden;out.text=k.textContent;out.high=k.getBoundingClientRect().height;
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_mode_keys_on_chat():
    # BUG6: the page loads 189-lazy.js before 189-lazybar.js; a first uiApply() in 189-lazy.js drew the bar before
    # LAZY_BAR was set, the throw stopped the script, and the bar never showed its mode keys again
    order = sorted(p.name for p in PAGE.glob('189-lazy*.js'))
    check('uiApply();' not in (PAGE / order[0]).read_text(encoding='utf-8').splitlines(), 'BUG6: no load-time uiApply before LAZY_BAR is set', order)
    has((PAGE / order[-1]).read_text(encoding='utf-8'), r'(?m)^uiApply\(\);', 'BUG6: the first uiApply() runs after LAZY_BAR is set')
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import tempfile
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', BAR_DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'bar.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=1400,800', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'BUG6: Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'BUG6: the page runs to its end', o.get('error'))
    eq((o.get('ctx'), o.get('hidden')), ('chat', False), 'BUG6: the key bar shows on the Chat page')
    text = o.get('text', '')
    check(text.startswith('NORMAL') and 'i type' in text and 'all keys' in text and o.get('high', 0) >= 20,
          'BUG6: the Chat page\'s bar has the mode and its keys with labels', o)


def test_insert_mode_kept():
    """B909: the + chat button opens the new chat in insert mode; an image pasted in the box keeps insert mode."""
    has(JS, r"if\(Date\.now\(\)<LZ\.wantUntil\)return;\n  t\.blur\(\)", 'B909: a wanted box focus is not handed back')
    has(JS, r"closest\('\[data-new\]'\)\)lazyWantBox\(\)", 'B909: the + chat button wants the box (new chat starts in insert mode)')
    has(JS, r"lazyKey\(e\)==='N'[^\n]*lazyWantBox\(\)", 'B909: N (new chat) wants the box too')
    has(JS, r"addEventListener\('paste'[^\n]*\n[^\n]*files[^\n]*\n  lazyWantBox\(\);[\s\S]{0,200}b\.focus\(", 'B909: an image paste keeps insert mode')


def test_box_kept_on_decide():
    """B910: a chat in insert mode that gets a DECIDE line (a redraw) keeps the box's focus."""
    has(JS, r"if\(LZ\.inBox\)return;\n  if\(Date", 'B910: a box focus given back by a redraw while typing is kept')
    has(JS, r"key==='Escape'\|\|e\.key==='Tab'\)LZ\.inBox=false", 'B910: Esc leaves insert mode for good')
    has(JS, r"addEventListener\('focusout'[^\n]*LZ\.inBox[\s\S]{0,300}b\.focus\(", 'B910: a box removed by a redraw gives the focus to the new box')


def test_box_kept_on_popup():
    """B912: a script's focus on a popup or sheet while the person types goes back to the box; only the person leaves."""
    has(JS, r"if\(LZ\.inBox&&!box&&lazyOn\(\)[\s\S]{0,200}b\.focus\(\{preventScroll:true\}\);keyBarDraw\(\)", 'B912: a focus taken by a popup returns to the box')
    has(JS, r"pointerdown',e=>\{if\(!\(e\.target\.closest&&e\.target\.closest\('\[data-in\]'\)\)\)LZ\.inBox=false", 'B912: a click elsewhere still leaves insert mode')


SHEET_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
uiSet('layout','lazy');uiSet('keybar',true);takeSnap(JSON.parse(JSON.stringify(FAKE)));render(true);await wait();
keyBarDraw();const kb=$('keybar').getBoundingClientRect();out.kbtop=kb.top;out.vh=innerHeight;
for(const n of ['ui','lazykeys']){const s=$('sheet');s.innerHTML='<h2>Pick an option for tournament mode</h2>';s._h='stale';
openSheet(n);await wait(900);s.getAnimations().forEach(a=>a.finish());const r=s.getBoundingClientRect();
out[n]={top:r.top,bottom:r.bottom,h:r.height,text:s.querySelector('h2').textContent,scroll:getComputedStyle(s).overflowY};closeSheet();await wait(100)}
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_sheets_above_key_bar():
    # BUG8: in the lazy layout on a desktop, Look and layout opened as a sliver cut off by the key bar: an empty open
    # sheet, as the BUG6 load-time throw stopped the script before SHEETS.ui was set. Headless virtual time runs no
    # transitions, so the driver finishes the sheet's slide before measuring it.
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import tempfile
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', SHEET_DRIVER + '</body>', 1)
    for size, tall in (('1400,800', 120), ('1400,360', 60)):
        sheets_in_window(chrome, html, size, tall)


UI_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
takeSnap(JSON.parse(JSON.stringify(FAKE)));render(true);await wait();store.set('ui:look','{"theme":"gone-theme","layout":7,"keybar":"x"}');out.stale=uiLook();
const sv=$('sidein').querySelector('[data-view="settings"]');if(sv)sv.click();else{S.view='settings';render(true)}await wait(200);let b=document.querySelector('[data-sheet="ui"]');out.real=!!b;  // Settings draws its button once its settings load; this stub has none
if(!b){b=document.createElement('button');b.className='btn';b.dataset.sheet='ui';$('body').appendChild(b)}b.click();
await wait(900);const s=$('sheet');s.getAnimations().forEach(a=>a.finish());const r=s.getBoundingClientRect();
const sel=s.querySelector('select[data-uiset="theme"]');out.open=s.classList.contains('open');out.h=r.height;out.top=r.top;out.vh=innerHeight;
out.head=(s.querySelector('h2')||{}).textContent;out.themes=sel?[...sel.options].map(o=>o.value):null;
if(sel){sel.value='ryha';sel.dispatchEvent(new Event('change',{bubbles:true}));await wait();out.ui=document.documentElement.dataset.ui||''}
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_ui_sheet_opens():
    """B911: Look and layout, pressed in the Standard layout (desktop and phone), draws its Theme select with all five themes."""
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import tempfile
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', UI_DRIVER + '</body>', 1)
    for size in ('1400,800', '390,800'):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            f = Path(tmp) / 'ui.html'
            f.write_text(html, encoding='utf-8')
            r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={size}', f'--user-data-dir={tmp}/chrome',
                                '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
        check(m, f'B911: Chromium runs the page ({size})', r.stderr[-800:])
        if not m:
            continue
        o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
        check('error' not in o, f'B911: the page runs to its end ({size})', o.get('error'))
        eq(o.get('stale'), {'theme': '', 'layout': 'standard', 'keybar': True}, f'B911: a saved look from an older page falls back to the defaults ({size})')
        eq(o.get('head'), 'Look and layout', f'B911: the ui sheet draws its heading ({size})')
        eq(o.get('themes'), ['', 'ryha', 'light', 'terminal', 'omarchy'], f'B911: the Theme select lists all five themes ({size})')
        check(o.get('open') and o.get('h', 0) > 120 and o.get('top', -1) < o.get('vh', 0), f'B911: the ui sheet shows in the window ({size})', o)
        eq(o.get('ui'), 'ryha', f'B911: picking ryha restyles the page ({size})')


def sheets_in_window(chrome: str, html: str, size: str, tall: int):
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'sheet.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', f'--window-size={size}', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'BUG8: Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'BUG8: the page runs to its end', o.get('error'))
    for n, head in (('ui', 'Look and layout'), ('lazykeys', 'Keys')):
        s = o.get(n) or {}
        eq(s.get('text'), head, f'BUG8: the {n} sheet shows its own words, not the sheet open before it ({size})')
        check(s.get('h', 0) > tall and s.get('top', -1) >= 0 and s.get('bottom', 1e9) <= o.get('kbtop', 0) + 1 and s.get('scroll') == 'auto',
              f'BUG8: the {n} sheet shows whole, above the key bar, and scrolls ({size})', o)


def test_n_new_chat():
    """B914: N opens a new chat on every panel, n everywhere but Plans (where it adds a task); both in insert mode."""
    has(JS, r"    N:lazyNewChat,", 'F841: N opens a new chat')
    check('c:lazyNewChat' not in JS, 'F841: c no longer starts a new chat (it opens Chats)')
    has(JS, r"n:\(\)=>lazyOnPlans\(\)\?lazyPress\('\[data-about=\"new\"\]','2'\):lazyNewChat\(\)", 'B914: n adds a task on Plans, else opens a new chat')
    has(JS, r"lazyOnPlans=\(\)=>'plan'===S\.view&&!S\.thread", 'B914: Plans is the plan view')
    has(JS, r"lazyKey\(e\)==='N'\|\|\(lazyKey\(e\)==='n'&&!lazyOnPlans\(\)\)\)[^\n]*lazyWantBox\(\)", 'B914: n and N want the box (insert mode)')
    has(JS, r"\['n N','new chat", 'F841: the keys list names n and N')


def test_d_deletes():
    """F599: D deletes the focused chat (its Delete, with Undo) or Plans row (menu Remove); else a toast; d stays drop."""
    has(JS, r"p:\(\)=>lazyRowAct\('park'\),D:lazyDelete,", 'F599: D runs the delete action')
    has(JS, r"d:\(\)=>lazyRowAct\('drop'\)", 'F599: lowercase d still drops')
    has(JS, r"\[data-del=\"\$\{CSS\.escape\(t\)\}\"\][^\n]*\n[^\n]*b\.click\(\)", 'F599: D on a chat row presses its own Delete (the Undo it shows)')
    has(JS, r"menuAct\('menu_remove',id\)", 'F599: D on a Plans row uses the menu Remove')
    has(JS, r"toast\('D: nothing to delete here'\)", 'F599: D on a row with no delete says so')
    has(JS, r"\['D','delete", 'F599: the keys sheet names D')
    has(JS, r"\['D','delete'\]", 'F599: the key bar names D')


TYPE_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50)),one=s=>document.querySelector(s);try{
uiSet('layout','lazy');takeSnap(JSON.parse(JSON.stringify(FAKE)));S.thread='c1';render(true);await wait();
FD.n='c1';FD.shown=true;FD.foot=null;FD.whole=false;FD.live={ok:true,ask:FAKE.asks.real,tasks:[]};one('.main').classList.add('sess');QN.back=0;render(true);await wait();
out.card=!!one('#dock .qcard:not(.qmin)');
const t=one('[data-in]');LZ.want=true;t.focus();
t.dispatchEvent(new KeyboardEvent('keydown',{key:'h',bubbles:true,cancelable:true}));t.value+='h';t.dispatchEvent(new Event('input',{bubbles:true}));await wait(200);
const b=one('[data-in]');out.v=b.value;out.f=document.activeElement===b;
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_first_letter_kept_on_decide():
    """B947: in lazyrunner, the first letter typed while a DECIDE card is open lands in the box (the card's shrink drew the box again from its stored draft)."""
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import tempfile
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', TYPE_DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'type.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=1400,800', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'B947: Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'B947: the page runs to its end', o.get('error'))
    check(o.get('card'), 'B947: the DECIDE card is open before typing', o)
    eq((o.get('v'), o.get('f')), ('h', True), 'B947: the first letter typed lands in the box, which keeps the focus')


NARROW_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50)),one=s=>document.querySelector(s),
key=(k,t)=>(t||document.activeElement||document.body).dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true}));try{
uiSet('layout','lazy');takeSnap(JSON.parse(JSON.stringify(FAKE)));S.view='home';S.thread=null;render(true);await wait(200);
out.w=$('app').clientWidth;out.on=lazyOn();
document.body.focus();key('2');await wait(200);out.view3=S.view;
key('9');await wait(300);out.drawer2=S.drawer;const a=document.activeElement;out.side2=$('side').contains(a);
document.getAnimations().forEach(x=>x.finish());  // headless virtual time holds the drawer's slide at its start
const r=a&&a.getBoundingClientRect();const hit=r&&document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);out.top2=!!(hit&&$('side').contains(hit));out.hit=hit&&hit.outerHTML.slice(0,80);
const a0=document.activeElement;key('k');await wait(300);out.j=S.drawer&&$('side').contains(document.activeElement)&&document.activeElement!==a0;
key('l');await wait(300);out.lclose=S.drawer;document.activeElement.blur();
S.drawer=true;render();await wait(200);key('Escape');await wait(200);out.esc=S.drawer;
S.thread=null;S.ctx=null;S.drawer=true;render();await wait(200);key('1');await wait(300);out.view1=S.view;out.drawer1=S.drawer;
S.drawer=true;render();await wait(200);one('#scrim').click();await wait(200);out.scrim=S.drawer;
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_narrow_window():
    """B971: in a narrow window (600px) the lazyrunner keys work: panel keys go, 2 opens the sidebar drawer on its rows,
    j moves there, Esc and a panel key close it, and the scrim closes it."""
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import tempfile
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', NARROW_DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'narrow.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=600,800', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'B971: Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'B971: the page runs to its end', o.get('error'))
    check(o.get('w', 999) < 760 and o.get('on'), 'B971: the window is narrow and the keys are on', o)
    eq(o.get('view3'), 'plan', 'F841: 2 opens Plans in a narrow window')
    check(o.get('drawer2') and o.get('side2') and o.get('top2'), 'F841: 9 opens the drawer on a chat row that is on top', o)
    check(o.get('j'), 'B971: j moves in the open drawer', o)
    eq(o.get('lclose'), False, 'B971: l on a drawer row opens it and closes the drawer')
    eq(o.get('esc'), False, 'B971: Esc closes the drawer')
    eq((o.get('view1'), o.get('drawer1')), ('home', False), 'B971: 1 in the open drawer goes Home and closes it')
    eq(o.get('scrim'), False, 'B971: the scrim closes the drawer')


def test_concept_rows_named():
    """B979: a concept's option rows take their names from its options page; with none, each shows its letter
    once (never 'A A'); a key hint such as '[h/l]' never shows in a card."""
    if not shutil.which('node'):
        return
    plan = ''.join((PAGE / f).read_text(encoding='utf-8') for f in ('070-plan.js', '070-plan_need.js', '070-plan_task.js'))
    logic = (PAGE / '010-plan.logic.js').read_text(encoding='utf-8')
    pick = lambda name: re.search(rf'^(?:const|function) {name}\b.*?(?=^(?:const|function|/\*) )', plan, re.S | re.M).group(0)
    hint = re.search(r'^const noKeyHint=.*$', logic, re.M).group(0)
    js = ('const isAnswer=k=>k.startsWith("need_ans");' + pick('optLetter') + pick('optShort') + pick('optRows') + hint + '\n' +
          'const acts=["need_ans0","need_ans1","need_ans2"];'
          'const named=optRows({acts,answers:[{label:"A"},{label:"B"},{label:"C"}],rows:[{name:"A · Team up",line:"g",rec:true},{name:"B: Race"},{name:"Option C - Mirror"}]});'
          'const bare=optRows({acts,answers:[{label:"A"},{label:"B (recommended)"},{label:"C"}]});'
          'console.log(JSON.stringify({named:named.map(r=>r.name),line:named[0].line,bare:bare.map(r=>r.name),rec:bare[1].rec,hint:noKeyHint("Pick one [h/l]"),keep:noKeyHint("Which? [A/B/C]")}))')
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    check(r.returncode == 0, 'B979: the option rows run', r.stderr)
    o = json.loads(r.stdout or '{}')
    eq(o.get('named'), ['Team up', 'Race', 'Mirror'], 'B979: rows are named from the options page')
    eq(o.get('line'), 'g', 'B979: a row keeps its grey line')
    eq(o.get('bare'), ['', '', ''], 'B979: with no names, a row shows just its letter')
    eq(o.get('rec'), True, 'B979: the recommended mark still holds with no names')
    eq(o.get('hint'), 'Pick one', 'B979: a key hint never shows in a card')
    eq(o.get('keep'), 'Which? [A/B/C]', 'B979: an answer bracket is not a key hint')


WORK_CHIPS_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
uiSet('layout','lazy');takeSnap(JSON.parse(JSON.stringify(FAKE)));S.view='plan';S.thread=null;render(true);await wait(300);
const bar=document.querySelector('.worksecs>.workjump'),q=document.querySelector('.planq');
out.w=$('app').clientWidth;out.on=lazyOn();out.chips=bar?[...bar.querySelectorAll('.chip')].filter(c=>c.offsetParent).map(c=>c.textContent):[];
if(bar&&q){const b=bar.getBoundingClientRect(),r=q.getBoundingClientRect();out.below=b.top>=r.bottom-1;out.ground=getComputedStyle(bar).backgroundColor}
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_work_chips():
    """B1063: in lazyrunner on a wide window, the Work page shows its section chips under Find a task, on a solid ground."""
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import tempfile
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', WORK_CHIPS_DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'chips.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=1280,900', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'B1063: Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'B1063: the page runs to its end', o.get('error'))
    check(o.get('w', 0) >= 760 and o.get('on'), 'B1063: the window is wide and lazyrunner is on', o)
    check('Running' in ' '.join(o.get('chips', [])) and 'Up next' in o.get('chips', []), 'B1063: the Work chips show in lazyrunner', o)
    check(o.get('below'), 'B1063: the chips sit under Find a task', o)
    check(o.get('ground') not in (None, 'rgba(0, 0, 0, 0)', 'transparent'), 'B1063: the chips have a solid ground', o)


SIDE_SCROLL_DRIVER = r"""<script>(async()=>{const out={},wait=ms=>new Promise(r=>setTimeout(r,ms||50));try{
uiSet('layout','lazy');takeSnap(JSON.parse(JSON.stringify(FAKE)));S.view='home';S.thread=null;render(true);await wait(200);
const side=$('side');const w=document.createElement('div');w.className='ni';w.style.width='2000px';w.textContent='wide';side.querySelector('.sidein').appendChild(w);
const rows=[...side.querySelectorAll('.ni,.row,[data-view]')];out.n=rows.length;let worst=0;
for(const r of rows){r.scrollIntoView({block:'nearest'});await wait(10);worst=Math.max(worst,side.scrollLeft)}
side.scrollLeft=300;await wait(100);worst=Math.max(worst,side.scrollLeft);out.left=worst;
}catch(e){out.error=String(e.stack||e)}const p=document.createElement('pre');p.id='out';p.textContent=JSON.stringify(out);document.body.appendChild(p)})()</script>"""


def test_side_no_sideways_scroll():
    """B1176: moving through the sidebar's rows never scrolls it sideways, which left rows as empty boxes."""
    chrome = next(filter(None, map(shutil.which, ('chromium', 'chromium-browser', 'google-chrome'))), None)
    if not chrome:
        print('  (no Chromium here: the page check is skipped)')
        return
    import tempfile
    import test_web_question_long as L
    html = re.sub(r'<link rel="stylesheet" href="https[^>]*>', '', W.page_html().decode())
    snap = json.dumps(L.snapshot()).replace('&', '&amp;').replace('"', '&quot;')
    html = html.replace('<head>', '<head>' + L.STUB.replace('<script>', f'<script data-snap="{snap}">', 1), 1).replace('</body>', SIDE_SCROLL_DRIVER + '</body>', 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        f = Path(tmp) / 'side.html'
        f.write_text(html, encoding='utf-8')
        r = subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--window-size=1280,800', f'--user-data-dir={tmp}/chrome',
                            '--virtual-time-budget=10000', '--dump-dom', f.as_uri()], capture_output=True, text=True, encoding='utf-8', timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    check(m, 'B1176: Chromium runs the page', r.stderr[-800:])
    if not m:
        return
    o = json.loads(m.group(1).replace('&quot;', '"').replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&'))
    check('error' not in o, 'B1176: the page runs to its end', o.get('error'))
    check(o.get('n', 0) > 3, 'B1176: the sidebar has rows', o)
    eq(o.get('left'), 0, 'B1176: the sidebar never scrolls sideways, so every row keeps its label')


def test_prune_notes_without_repo():
    from agent_runner import control_misc, state
    was = state.C
    state.C = None
    try:
        eq(control_misc.prune_notes(now=10 ** 10), 0, 'B1318: prune_notes with no repository loaded prunes nothing, never raises')
    finally:
        state.C = was


def test_caps_lock_and_shift():
    """B1340: Caps Lock never changes a shortcut; Shift+letter is the letter unless the letter has its own Shift key."""
    has(JS, r"const k=lazyKey\(e\), inSide=", 'B1340: the lazy keys read the key through lazyKey')
    has(JS, r"function lazyPageKey\(e\)\{\n  const k=lazyKey\(e,", 'B1340: the page keys read the key through lazyKey')
    if not shutil.which('node'):
        return
    run = (PAGE / '189-lazyrun.js').read_text(encoding='utf-8')
    start = JS.index('const LAZY_PANELS=')
    js = JS[start:JS.index('const LAZY_ROW_KEYS=')] + run[run.index('const LAZY_RUN_KEYS='):].split('\n')[0] + '\n' \
        + JS[JS.index('const LAZY_GO_KEYS='):JS.index('/* the keys inside a page;')] + \
        '''
const ev=(key,caps)=>({key,getModifierState:m=>m==='CapsLock'&&caps});
const cases=[['j',false],['J',true],['k',false],['K',true],['J',false],['j',true],['n',false],['N',true],['N',false],['n',true],
  ['C',false],['c',true],['C',true],['H',false],['h',true],['W',true],['w',false],['p',false],['g',true],['G',false],['Enter',true],['1',true]];
console.log(JSON.stringify(cases.map(([k,c])=>lazyKey(ev(k,c)))));
'''
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    want = ['j', 'j', 'k', 'k', 'J', 'J', 'n', 'n', 'N', 'N',
            'c', 'c', 'c', 'H', 'H', 'W', 'W', 'p', 'G', 'G', 'Enter', '1']
    eq(r.stdout.strip(), json.dumps(want).replace(' ', ''),
       'B1340: j, J with Caps Lock, n/N with and without Caps Lock and Shift+letter give the same shortcuts ' + r.stderr)


def main() -> int:
    return report([test_caps_lock_and_shift, test_prune_notes_without_repo, test_side_no_sideways_scroll, test_work_chips, test_concept_rows_named, test_narrow_window, test_first_letter_kept_on_decide, test_d_deletes, test_n_new_chat, test_box_kept_on_popup, test_ui_sheet_opens, test_box_kept_on_decide, test_insert_mode_kept, test_sheets_above_key_bar, test_mode_keys_on_chat, test_terminal_follows_theme, test_run_keys_work_only, test_switch_keeps_normal, test_key_bar_one_line, test_all_projects, test_page_mode, test_jk_previews_chat, test_panel_sets_match, test_run_keys, test_themes_css, test_js_parses])


if __name__ == '__main__':
    import sys
    sys.exit(main())
