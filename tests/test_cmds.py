#!/usr/bin/env python3
"""C26: `attach` with no name is the run view (its log, live, and its keys, posted to KEYS); `attach sN|cN` a
session's own terminal; `attach feed|board` the TUI. F80: `list` and `attach N` read the hidden sessions'
markers, never a terminal multiplexer.

    python3 tests/test_cmds.py        (no tmux, no agent; a few seconds)
"""
from __future__ import annotations

import io
import tempfile
import time
from pathlib import Path
from unittest import mock

from _check import check, eq, report

from agent_runner import cmds as M  # noqa: E402
from agent_runner import loop as LP  # noqa: E402
from agent_runner import plan as P  # noqa: E402
from agent_runner import run_view as RV  # noqa: E402

ROOT = Path('/tmp/c26/proj')


def attach(which: str, sock: Path | None = None) -> tuple[int, list]:
    """`attach which` with the run view, the TUI and a session's socket stood in for: (exit code, what ran)."""
    ran: list = []
    with mock.patch.object(M, 'init'), mock.patch.object(M, 'ROOT', ROOT), mock.patch.object(M.plat, 'WINDOWS', False), \
            mock.patch.object(RV, 'run_view', lambda: ran.append('run view') or 0), \
            mock.patch.object(M, 'session_socket', lambda name: sock), \
            mock.patch.object(M, 'attach_session', lambda s, name: ran.append(('attach', name, s)) or 0), \
            mock.patch.object(M, 'hidden_attach', lambda _: ''):
        return M.cmd_attach([which] if which else []), ran


def test_attach_routes():
    print('C26: attach, attach run, attach feed|board, attach cN')
    eq(attach(''), (0, ['run view']), 'attach with no name is the run view')
    eq(attach('run'), (0, ['run view']), 'attach run is the run view too')
    sock = Path('/tmp/c26/proj/.runner/control4.sock')
    eq(attach('c4', sock), (0, [('attach', 'c4', sock)]), 'attach c4 goes through its shim\'s socket')
    eq(attach('s9'), (1, []), 'a session that is not up: exit 1, nothing run')


def test_run_view_posts_keys():
    print("C26: the run view shows the log and posts a typed 's!' to KEYS")
    d = Path(tempfile.mkdtemp(prefix='c26-view-'))
    (d / 'run.log').write_text('=== 2026-11-22T10:00:00 run: 2 slots\n', encoding='utf-8')

    class Notes:
        @staticmethod
        def notes(*parts):
            return d.joinpath(*parts)

    out = io.StringIO()
    with mock.patch.object(LP, 'C', Notes), mock.patch.object(RV, 'C', Notes):
        code = RV.run_view(stdin=io.StringIO('s!\nwhat\n\n?\n'), out=out, poll=0.05,
                           until=time.monotonic() + 1.0, check_up=False)
        posted = P.take(Notes, 'KEYS')
    text = out.getvalue()
    eq(code, 0, 'the view ends (here at its deadline) with 0')
    eq(posted, ['s!', 'remote'], "'s!' and the empty line (Remote Control) reach KEYS; '?' and an unknown line do not")
    eq('run: 2 slots' in text, True, 'the log shows')
    eq(text.count('runner keys:'), 2, 'the keys once at the start and again on ?')
    eq('Ctrl-C leaves this view' in text and '\nnow: ' not in text, True,
       'the view says Ctrl-C leaves it, and no state line of its own process')
    eq("unknown key 'what'" in text, True, 'an unknown line says so')
    eq(RV.view_key('slots 4'), 'slots 4', 'slots N is a key')
    eq(RV.view_key('  +  '), '+', 'spaces around a key are dropped')
    eq((RV.view_key('p on'), RV.view_key('s off'), RV.view_key('u on')), ('p on', 's off', None),
       'a key with on/off goes as the run reads it; u takes none')


A = Path('/tmp/f80/alpha')
B = Path('/tmp/f80/beta')
C_ = Path('/tmp/f80/gamma')
HIDDEN = {A: {'feed': 40, 'c1': 41, 's1': 42}, B: {'c2': 50}, C_: {}}
TITLES = {A: {1: 'alpha · 1 · Pairing broken'}}
INFO = {A: {'up': True, 'state': 'running', 'slots': 2, 'running': {'1': 'F80'}, 'since': {'1': 1000.0}},
        B: {'up': False}, C_: {'up': False}}


def test_list_two_projects():
    print('F80: the hidden sessions of two projects give the numbered list')
    ps = M.device_projects(HIDDEN, info=INFO.get, now=1000.0 + 12 * 60, titles=TITLES)
    eq([p['name'] for p in ps], ['alpha', 'beta'], 'each project with sessions, by name; one with none and no run left out')
    eq([(r['n'], r['name'], r['what']) for p in ps for r in p['rows']],
       [(1, 'run', 'the run'), (2, 'feed', 'runner feed'), (3, 'c1', 'Pairing broken'), (4, 's1', 'F80 · 12m'),
        (5, 'c2', 'control session')], 'run, feed, cN with titles from state, sN with task and minutes, 1..N')
    text = M.list_text(ps)
    eq(text.splitlines()[0], f'alpha  run up: running · 2 slots  ({A})', 'the project line says the run and slots')
    eq('no run up' in text and '    4  s1    F80 · 12m' in text, True, 'beta has no run; s1 shows its task')
    eq(M.list_text([]), 'no agent-runner sessions on this device\n', 'nothing to list says so')


def test_attach_number():
    print('F80: attach 3 / attach <project> X run that project\'s attach, from its own checkout')
    ps = M.device_projects(HIDDEN, info=INFO.get, now=2000.0, titles=TITLES)
    for argv, want in ((['3'], (A, 'c1')), (['beta', 'c2'], (B, 'c2')), (['alpha', 'feed'], (A, 'feed')),
                       (['alpha', 'run'], (A, 'run'))):
        went, ran = [], []
        real = M.cmd_attach
        with mock.patch.object(M, 'device_sessions', lambda: ps), mock.patch.object(M.plat, 'WINDOWS', False), \
                mock.patch.object(M.os, 'chdir', went.append), \
                mock.patch.object(M, 'cmd_attach', lambda a: ran.append(a) or 0):
            eq(real(argv), 0, f'attach {" ".join(argv)} succeeds')
        eq((went, ran), ([want[0]], [[want[1]]]), f'attach {" ".join(argv)} is {want[1]} of {want[0].name}')
    with mock.patch.object(M, 'device_sessions', lambda: ps):
        eq(M.cmd_attach(['9']), 1, 'a number not listed fails')
        eq(M.cmd_attach(['beta', 's1']), 1, 'a session the project does not have fails')


def test_windows_hidden_consoles():
    print('F80: Windows lists the hidden slot consoles; attach N shows that console')
    ps = M.device_projects({A: {'s1': 4242}}, info={A: {'up': False}}.get, now=1000.0 + 60)
    eq([(r['n'], r['name'], r['what'], r['pid']) for p in ps for r in p['rows']], [(1, 's1', 'idle', 4242)],
       'the console is listed')
    went, ran, real = [], [], M.cmd_attach
    with mock.patch.object(M, 'device_sessions', lambda: ps), mock.patch.object(M.plat, 'WINDOWS', True), \
            mock.patch.object(M.os, 'chdir', went.append), \
            mock.patch.object(M, 'cmd_attach', lambda a: ran.append(a) or 0):
        eq(real(['1']), 0, 'attach 1 succeeds')
    eq((went, ran), ([A], [['s1']]), "it is that project's attach s1, which shows the console or names the log")


C = Path('/tmp/f80/gamma')
RUNS = [{'root': A, 'name': 'alpha', 'run': {'up': True, 'slots': 2}, 'rows': []},
        {'root': B, 'name': 'beta', 'run': {'up': False}, 'rows': []},                # sessions, no run: left out
        {'root': C, 'name': 'gamma', 'run': {'up': True, 'slots': 1}, 'rows': []}]
FACTS = {A: {'left': 4, 'stopping': False, 'link': 'http://alpha:8770/?t=x'},
         B: {'left': 2, 'stopping': False, 'link': ''},
         C: {'left': 0, 'stopping': True, 'link': 'http://gamma:8770/?t=y'}}


def keys(*ks):
    it = iter(ks)
    return lambda: next(it)


def rows(here):
    return M.picker_rows(RUNS, here, info=lambda r: {'up': False}, facts=lambda r, run: FACTS.get(r, {}))


def test_picker_rows():
    print('F91: the run picker lists runs only; the current folder\'s project is row 1, marked here')
    eq([r['name'] for r in rows(None)], ['alpha', 'gamma'], 'outside a project: each run, no sessions-only project')
    rs = rows(C)
    eq([(r['name'], r['here']) for r in rs], [('gamma', True), ('alpha', False)], 'here is row 1')
    rs = rows(B)
    eq([(r['name'], r['here'], r['run'].get('up')) for r in rs][0], ('beta', True, False),
       'a project whose run is not up still shows when it is here')
    text = M.picker_text(rs, 0)
    eq('(not running)' in text.splitlines()[2] and 'here' in text.splitlines()[2], True, 'row 1 says not running, here')
    eq('> 1  beta' in text, True, 'row 1 is selected')
    eq('stopping' in M.picker_text(rows(None), 0), True, 'a stopping run says so instead of its tasks left')


def test_picker_keys():
    print('F91: j/k, the arrows, digits and Enter pick the right run; q and Esc quit')
    rs = rows(None) + rows(None)  # four rows
    shown = []
    eq(M.pick_run(rs, keys('enter'), shown.append), 0, 'Enter at once picks row 1')
    eq('> 1' in shown[0], True, 'row 1 is selected first')
    eq(M.pick_run(rs, keys('j', 'j', 'k', 'enter'), shown.append), 1, 'j j k Enter picks row 2')
    eq(M.pick_run(rs, keys('down', 'down', 'down', 'down', 'down', 'enter'), shown.append), 3, 'down stops at the end')
    eq(M.pick_run(rs, keys('up', 'enter'), shown.append), 0, 'up stops at the top')
    eq(M.pick_run(rs, keys('3'), shown.append), 2, 'a digit picks that row')
    eq(M.pick_run(rs, keys('9', 'q'), shown.append), None, 'a digit past the list does nothing; q quits')
    eq(M.pick_run(rs, keys('esc'), shown.append), None, 'Esc quits')


def test_launcher_actions():
    print('F91: in the launcher, c calls its action; q goes back to the picker; Enter opens the run page; no w or t key')
    called = []
    acts = {'w': lambda u: called.append(('w', u)) or 'opened', 'c': lambda u: called.append(('c', u)) or 'copied',
            't': lambda root: called.append(('t', root)) or ''}
    shown = []
    row = rows(None)[0]
    eq(M.launch(row, keys('w', 't', 'c', 'enter', 'q'), shown.append, acts), 'back', 'Enter stays, q goes back')
    eq(called, [('c', FACTS[A]['link']), ('w', FACTS[A]['link'])], 'w and t do nothing, c copies, Enter opens the page')
    eq('⏎ open the run page' in shown[0] and 'terminal UI' not in shown[0], True, 'the hint line says Enter opens the page')
    eq('● run up · 2 slots · 4 tasks left' in shown[0] and FACTS[A]['link'] in shown[0], True,
       'the launcher shows the status and the link')
    eq('copied' in shown[3] and 'control: agent-runner --help' in shown[3], True, 'what c said, and the footer')
    seen = []
    code = M.cmd_pick(None, keys('2', 'q', 'enter', 'q', 'q'), seen.append, acts,
                      sessions=lambda: RUNS)
    eq(code, 0, 'q in the launcher goes back, Enter picks again, q back and q quits')
    eq([s.splitlines()[0] for s in seen if 'pick a run' not in s][:2], ['\x1b[1mgamma\x1b[0m [0 all runs]  ' + str(C),
       '\x1b[1malpha\x1b[0m [0 all runs]  ' + str(A)], 'row 2 (gamma) first, then back on row 1 (alpha)')


def test_launcher_not_up_f402a():
    print('F402a: a row whose run is not up opens the launcher; only its s starts the run')
    from agent_runner import theme as TH
    infos, facts, started, called, links = [{'up': False}], [FACTS[B]], [], [], ['http://home/p/beta/?t=h']
    up_at = {'up': True, 'slots': 3, 'at': '2999-01-01T00:00:00'}

    def background(argv, by=''):
        started.append((argv, by, Path.cwd()))
        print('why it failed', file=M.sys.stderr)
        return 1 if fail else 0
    acts = {k: (lambda a, k=k: called.append((k, a)) or '') for k in 'wtc'}
    acts['page'] = lambda r: called.append(('page', r)) or ('opened', '')  # F402b1: w while no run is up
    with tempfile.TemporaryDirectory() as d, mock.patch.object(M, 'run_info', lambda r: infos[-1]), \
            mock.patch.object(M, 'run_facts', lambda r, run: dict(facts[-1])), \
            mock.patch.object(M, 'home_link', lambda r: links[-1]), \
            mock.patch.object(M, 'cmd_background', background):
        here = Path(d).resolve()
        for paint in (None, M.PickerPaint(TH.get('terminal'), 256, 120)):
            called.clear()
            shown: list[str] = []
            eq(M.cmd_pick(here, keys('enter', 'w', 't', 'c', 'enter', 'q', 'q'), shown.append, acts,
                          sessions=lambda: RUNS, paint=paint), 0, 'picked, each key, back, quit')
            eq(started, [], 'nothing started')
            eq(called, [('c', links[0]), ('page', here)], 'Enter opens its page with no run, c takes Home\'s link')
            text = M.re.sub(r'\x1b\[[0-9;]*[mK]', '', shown[1])
            check('not running · 2 tasks left' in text and 'start the run' in text and 'run up' not in text
                  and links[0] in text, 'the launcher says so and offers s', text)
        links.append('')
        shown = []
        called.clear()
        M.cmd_pick(here, keys('enter', 'c', 'enter', 'q', 'q'), shown.append, {**acts, 'page': lambda r: ('opened', 'http://own/')},
                   sessions=lambda: RUNS)
        check(not called and shown[2].count('no run page yet') == 2, 'Home does not route it: no page yet', shown[2])
        check('opening the run page' in shown[3] and 'opened' in shown[4] and 'http://own/' in shown[4],
              'w opens it all the same, and its link shows', shown[4])
        cwd, fail, shown = Path.cwd(), True, []
        M.cmd_pick(here, keys('enter', 's', 'q', 'q'), shown.append, acts, sessions=lambda: RUNS)
        check('starting the run' in shown[2] and 'why it failed' in shown[3] and 'not running' in shown[3],
              's that fails: the error, in the launcher', shown[3])
        fail, shown = False, []
        facts.append({'left': 2, 'stopping': False, 'link': 'http://beta/?t=r'})
        infos[:] = [{'up': False}]
        real = M.cmd_background
        with mock.patch.object(M, 'cmd_background', lambda argv, by='': (infos.append(up_at), real(argv, by))[1]):
            M.cmd_pick(here, keys('enter', 's', 's', 'q', 'q'), shown.append, acts, sessions=lambda: RUNS)
        check('● run up · 3 slots · 2 tasks left' in shown[3] and 'http://beta/?t=r' in shown[3]
              and 'start the run' not in shown[3], 's: the launcher again, the run up, with its link', shown[3])
        eq(started, [([], 'picker', here)] * 2, 'cmd_background by the picker, in its checkout; s does nothing once up')
        eq(Path.cwd(), cwd, 'the folder is put back')
        row = {'root': here, 'name': 'beta', 'run': {'up': False}, 'link': ''}
        infos.append({**up_at, 'at': '2000-01-01T00:00:00'})
        M.started_row(row, '2026-11-24T00:00:00')
        eq(row['run'], {'up': True}, 'an earlier run\'s STATE gives no slot count')


def test_launcher_no_tui_f402a():
    print('C65a: the launcher has no terminal UI option and no w key; cmds.py does not import tui')
    from agent_runner import theme as TH
    for paint in (None, M.PickerPaint(TH.get('terminal'), 256, 120)):
        shown = []
        M.launch(rows(None)[0], keys('q'), shown.append, {}, paint)
        text = M.re.sub(r'\x1b\[[0-9;]*[mK]', '', shown[0])
        check('terminal UI' not in text and 'TUI' not in text and '⏎ open the run page' in text
              and 'w  open' not in text and 'w open' not in text, 'the launcher text', text)
    check('import tui' not in open(M.__file__).read(), 'cmds.py imports no tui helper')


def test_launcher_local_first_f865a():
    print('F865a: the launcher shows the localhost link first, the other-devices link under it; l copies the localhost one')
    from agent_runner import theme as TH
    p = M.PickerPaint(TH.get('terminal'), 256, 120)
    local, other = 'http://localhost:8100/?t=k', 'https://box.ts.net/?t=k'
    for paint in (None, p):
        row = {'name': 'alpha', 'root': A, 'here': False, 'run': {'up': True}, 'link': other, 'local': local}
        copied, shown = [], []
        eq(M.launch(row, keys('c', 'l', 'q'), shown.append, {'c': lambda u: copied.append(u) or 'copied'}, paint), 'back', 'q back')
        lines = [M.re.sub(r'\x1b\[[0-9;]*[mK]', '', x) for x in shown[0].splitlines()]
        i = next(n for n, x in enumerate(lines) if x == local)
        eq(lines[i + 1], 'other devices: ' + other, f'other devices under localhost (paint={paint is not None})')
        eq('copy the other-devices link' in shown[0] and 'copy the localhost link' in shown[0], True, 'c and l labels')
        eq(copied, [other, local], 'c copies the other-devices link, l the localhost one')
        row = {'name': 'alpha', 'root': A, 'here': False, 'run': {'up': True}, 'link': other, 'local': ''}
        text = M.launcher_text(row, '', paint)
        eq(('other devices' in text, 'copy the link' in text), (False, True), 'no localhost link: as before')
    print('F865a: a run not up that Home routes gets its localhost link too')
    row = {'name': 'alpha', 'root': A, 'here': False, 'run': {}, 'link': '', 'local': ''}
    shown = []
    with mock.patch.object(M, 'home_link', lambda r: other):
        M.launch(row, keys('q'), shown.append, {'local': lambda r: local})
    eq(local in shown[0] and 'other devices: ' + other in shown[0], True, 'Home-routed: both links')


def test_picker_colours():
    print('F109: the run picker and the launcher in the run page\'s colours; none with NO_COLOR or no terminal')
    from agent_runner import theme as TH
    eq(TH.sgr(TH.get('terminal'), 'yellow', 8), '33', 'terminal theme: the terminal\'s own yellow')
    eq(TH.sgr(TH.get('terminal'), 'bblue', 256), '94', 'bright blue as a bright ANSI colour')
    eq(TH.sgr(TH.get('terminal'), 'sel', 256, True), '41', 'the bar on the terminal\'s red')
    eq(TH.sgr(TH.get('terminal'), 'fg', 256), '39', 'its own foreground')
    eq(TH.sgr(TH.get('ryha'), 'sel', 1 << 24, True), '48;2;127;29;29', 'ryha\'s dark red bar in 24-bit')
    eq(TH.sgr(TH.get('ryha'), 'accent', 256), f'38;5;{TH.xterm256("#ef4444")}', 'the nearest of 256')
    eq(TH.sgr(TH.get('ryha'), 'green', 8), '32', 'the basic green on 8 colours')
    eq((TH.terminal_colours({'COLORTERM': 'truecolor'}), TH.terminal_colours({'TERM': 'xterm-256color'}),
        TH.terminal_colours({'TERM': 'xterm'})), (1 << 24, 256, 8), 'colours from COLORTERM and TERM')
    p = M.PickerPaint(TH.get('terminal'), 256, 120)
    rs = rows(C)
    text = M.picker_text(rs, 0, p)
    lines = text.splitlines()
    eq(lines[0].startswith('\x1b[1;31magent-runner'), True, 'the title in the accent')
    eq('\x1b[1;41;97m' in lines[2] and lines[2].endswith('\x1b[K\x1b[0m'), True,
       'the focused row on the bar, erased to the end of the line')
    eq('\x1b[33m' in lines[2] and 'stopping' in lines[2], True, 'stopping in yellow on the bar')
    eq('\x1b[1;33m2\x1b[0m' in lines[3], True, 'the other rows\' numbers are keys: yellow')
    eq('\x1b[32midle · 2 slots' in lines[3] and '\x1b[90m' + str(A) in lines[3], True, 'slots green, the path dim')
    eq('\x1b[1;33mj/k\x1b[0m move' in lines[-1] and '\x1b[1;94mq' in lines[-1], True,
       'the hint line: keys yellow, q bright blue')
    plain = M.re.sub(r'\x1b\[[0-9;]*[mK]', '', lines[2])
    eq(len(plain), 119, 'the bar runs across the width')
    seen = []
    with mock.patch.object(M, 'run_facts', lambda r, run: FACTS.get(r, {})):
        eq(M.cmd_pick(None, keys('1', 'c', 'q', 'q'), seen.append, {'c': lambda u: 'link copied'},
                      sessions=lambda: RUNS, paint=p), 0, 'pick, copy, back, quit')
    launcher = seen[1]
    eq(launcher.startswith('\x1b[1;31malpha'), True, 'the launcher\'s name in the accent')
    eq('\x1b[4;94m' + FACTS[A]['link'] in launcher, True, 'the link underlined in blue')
    eq('\x1b[90m[\x1b[0m\x1b[1;33mc\x1b[0m copy the link' in launcher, True, 'keys as the run page\'s buttons')
    eq('link copied' in seen[2] and '\x1b[1;94mq\x1b[0m\x1b[90m back' in seen[2], True, 'what c said; q back in blue')
    eq('\x1b[1;33m⏎\x1b[0m open the run page' in launcher and 'done' not in launcher, True, '⏎ open the run page')
    with mock.patch.object(M.sys.stdout, 'isatty', lambda: True, create=True):
        eq(M.picker_paint(None, {'NO_COLOR': '1', 'TERM': 'xterm-256color'}), None, 'NO_COLOR: bold and dim only')
        got = M.picker_paint(None, {'TERM': 'xterm-256color'})
        eq((got.colours, got.theme['accent']), (256, TH.get(TH.DEFAULT)['accent']), 'else the default theme')
    with mock.patch.object(M.sys.stdout, 'isatty', lambda: False, create=True):
        eq(M.picker_paint(None, {'TERM': 'xterm-256color'}), None, 'not a terminal: no colour')


def test_run_facts_https_link():
    print('B135: the run page link names the Tailscale Serve https address first, as run status does')
    http = ['http://box:8123/?t=tok', 'http://192.168.1.5:8123/?t=tok']
    seen = []

    def https(port, token):
        seen.append((port, token))
        return ['https://box.tail.ts.net/?t=tok']
    eq(M.page_link(http, https), 'https://box.tail.ts.net/?t=tok', 'the https address first')
    eq(seen, [(8123, 'tok')], 'asked for the port and token of web.url')
    eq(M.page_link(http, lambda p, t: []), http[0], 'no Tailscale Serve: the first http address')
    eq(M.page_link([], https), '', 'no addresses: no link')
    with tempfile.TemporaryDirectory() as d:
        notes = Path(d)
        (notes / 'TODO.md').write_text('- [ ] **B1** one\n', encoding='utf-8')
        (notes / 'web.url').write_text('\n'.join(http) + '\n', encoding='utf-8')

        class FakeConfig:
            def __init__(self, root):
                self.root, self.run = root, {'agent': 'claude'}
                self.file = notes / 'runner.toml'
                self.todo = notes / 'TODO.md'

            def notes(self, *parts):
                return notes.joinpath(*parts)
        with mock.patch('agent_runner.config.Config', FakeConfig):
            got = M.run_facts(notes, {'up': True}, https)
    eq((got['left'], got['link']), (1, 'https://box.tail.ts.net/?t=tok'), 'run_facts gives the https link')


class FakeTerm(io.StringIO):
    def isatty(self):
        return True


def test_copy_link_fallbacks():
    print('F117: copy_link gives wl-copy the Wayland socket, falls back to OSC 52, then to the link by hand')
    url = 'https://example.test/run'
    with tempfile.TemporaryDirectory() as d:
        Path(d, 'wayland-1').touch()
        Path(d, 'wayland-1.lock').touch()
        env = {'XDG_RUNTIME_DIR': d, 'PATH': '/bin'}
        with mock.patch.dict(M.os.environ, env, clear=True):
            eq(M.wayland_env()['WAYLAND_DISPLAY'], 'wayland-1', 'WAYLAND_DISPLAY unset: the socket found')
            ran = []
            with mock.patch.object(M.shutil, 'which', lambda n: n == 'wl-copy'), \
                    mock.patch.object(M.sp, 'run', lambda argv, **k: ran.append(k['env']) or mock.Mock(returncode=0)):
                eq(M.copy_link(url, FakeTerm()), 'link copied', 'wl-copy works with the socket')
            eq(ran[0]['WAYLAND_DISPLAY'], 'wayland-1', 'wl-copy given WAYLAND_DISPLAY')
        with mock.patch.dict(M.os.environ, {**env, 'WAYLAND_DISPLAY': 'wayland-0'}, clear=True):
            eq(M.wayland_env(), None, 'WAYLAND_DISPLAY set: the environment as it is')
    b64 = 'aHR0cHM6Ly9leGFtcGxlLnRlc3QvcnVu'
    with mock.patch.object(M.shutil, 'which', lambda n: True), \
            mock.patch.object(M.sp, 'run', lambda argv, **k: mock.Mock(returncode=1)):
        with mock.patch.dict(M.os.environ, {'PATH': '/bin'}, clear=True):
            term = FakeTerm()
            eq(M.copy_link(url, term), 'link copied (terminal)', 'no tool works: OSC 52')
            eq(term.getvalue(), f'\x1b]52;c;{b64}\x07', 'the OSC 52 sequence')
        with mock.patch.dict(M.os.environ, {'PATH': '/bin', 'TMUX': '/tmp/tmux-1/default,1,0'}, clear=True):
            term = FakeTerm()
            eq(M.copy_link(url, term), 'link copied (terminal)', 'in tmux: OSC 52 too')
            eq(term.getvalue(), f'\x1b]52;c;{b64}\x07\x1bPtmux;\x1b\x1b]52;c;{b64}\x07\x1b\\',
               'plain for set-clipboard, then wrapped for tmux passthrough')
        eq(M.copy_link(url, io.StringIO()).endswith(url), True, 'no terminal either: the link by hand')


def test_copy_link_daemon_b153():
    print('B153: copy_link returns at once when wl-copy forks a daemon that keeps its stdout open')
    with tempfile.TemporaryDirectory() as d:
        if M.os.name == 'nt':  # a batch file stands in for the tool, ping for the daemon it leaves
            Path(d, 'wl-copy.bat').write_text('@start "" /b "%SystemRoot%\\System32\\ping.exe" -n 4 127.0.0.1\n@exit /b 0\n')
        else:
            stub = Path(d, 'wl-copy')
            stub.write_text('#!/bin/sh\ncat >/dev/null\n( sleep 3 ) &\nexit 0\n')
            stub.chmod(0o755)
        with mock.patch.dict(M.os.environ, {'PATH': d, 'WAYLAND_DISPLAY': 'wayland-0'}):
            t0 = time.monotonic()
            said = M.copy_link('https://example.test/run', FakeTerm())
            took = time.monotonic() - t0
    eq(said, 'link copied', 'the clipboard tool, not OSC 52')
    check(took < 1, f'within 1 s (took {took:.2f} s)')


def test_launcher_back_b153():
    print('B153: 0 in the launcher, or 0 in the TUI its t opened, goes back to the pick-a-run screen')
    row = rows(None)[0]
    shown = []
    eq(M.launch(row, keys('0'), shown.append, {}), 'back', '0 goes back')
    check(shown[0].splitlines()[0].startswith(f'\x1b[1m{row["name"]}\x1b[0m [0 all runs]'),
          'the name first, with its key', shown[0])


def test_bare_not_a_tty():
    print('F91: bare agent-runner with no terminal (or in a slot) starts the run as before, no picker')
    from agent_runner import cli
    for tty, slot in ((False, ''), (True, '1')):
        got = []
        with mock.patch.object(M.sys.stdin, 'isatty', lambda: tty, create=True), \
                mock.patch.object(M.sys.stdout, 'isatty', lambda: tty, create=True), \
                mock.patch.dict(M.os.environ, {'AGENT_RUNNER_SLOT': slot} if slot else {}), \
                mock.patch('agent_runner.config.toplevel', lambda *a: ROOT), \
                mock.patch.object(cli, 'skill', lambda: None), mock.patch.object(cli, 'user_hook', lambda: None), \
                mock.patch.object(M, 'cmd_pick', lambda *a, **k: got.append('pick') or 0), \
                mock.patch('agent_runner.cmds.cmd_background', lambda argv: got.append('background') or 0):
            eq(M.picker_wanted(), False, f'no picker (tty {tty}, slot {slot or "unset"})')
            eq((cli.main([]), got), (0, ['background']), 'bare starts the run, as today')
    with mock.patch.object(M.sys.stdin, 'isatty', lambda: True, create=True), \
            mock.patch.object(M.sys.stdout, 'isatty', lambda: True, create=True), mock.patch.dict(M.os.environ):
        M.os.environ.pop('AGENT_RUNNER_SLOT', None)
        eq(M.picker_wanted(), True, 'at a terminal, not a slot: the picker')


def test_started_by_logged():
    print('B145: cmd_background logs who started the run, with its tty and parent pid, in run.log and events.jsonl')
    import json
    with tempfile.TemporaryDirectory() as d:
        notes = Path(d)
        ev = notes / 'events.jsonl'
        spawned = []

        class Up:
            def poll(self):
                return None

        def spawn(argv, out):
            spawned.append(argv)
            ev.open('a').write(json.dumps({'time': '2026-11-23T00:00:00', 'kind': M.EV_RUN_UP, 'slots': 2}) + '\n')
            return Up()
        with mock.patch.object(M, 'init'), mock.patch.object(M, 'drop_session_env'), \
                mock.patch.object(M, 'run_up', lambda: False), mock.patch.object(M, 'remote_ready', lambda: True), \
                mock.patch.object(M, 'C', mock.Mock(notes=lambda n: notes / n)), mock.patch.object(M, 'events_file', lambda: ev), \
                mock.patch.object(M, 'background_argv', lambda: ['run']), \
                mock.patch.object(M.plat, 'service_scope', lambda: ['scope']), \
                mock.patch.object(M.plat, 'spawn_detached', spawn), mock.patch.object(M, 'started_note', lambda *a: ''), \
                mock.patch.dict(M.os.environ, {M.STARTED_BY_ENV: 'Home start'}):
            eq(M.cmd_background([], by='picker'), 0, 'the run comes up')
            check(M.STARTED_BY_ENV not in M.os.environ, 'the marker is not passed on to the run')
            eq(M.cmd_background([], by='picker'), 0, 'and again, with no marker set')
        eq(spawned, [['scope', 'run']] * 2, 'B800: out of the service it is started in')
        recs = [r for l in ev.read_text().splitlines() if (r := json.loads(l))['kind'] == M.EV_STARTED_BY]
        eq([r['by'] for r in recs], ['Home start', 'picker'], 'AGENT_RUNNER_STARTED_BY wins over the caller\'s `by`')
        eq(recs[0]['ppid'], M.os.getppid(), 'with the parent pid')
        check(bool(recs[0]['tty']), 'and the tty (or no tty)')
        log = (notes / 'run.log').read_text()
        check('run started by Home start (tty ' in log and f'parent pid {M.os.getppid()}' in log,
              'run.log says it too')


def test_started_by_tty_b760():
    print('B760: started_by_record names the tty, or a fallback where Python has no os.ttyname (Windows)')
    from types import SimpleNamespace

    def tty(ttys: tuple, **names) -> str:
        fake = SimpleNamespace(isatty=lambda fd: fd in ttys, getppid=lambda: 1, **names)
        with mock.patch.object(M, 'os', fake):
            return M.started_by_record('picker')['tty']

    def unnamed_stdin(fd):
        if fd == 0:
            raise OSError('no name')
        return f'/dev/pts/{fd}'
    eq(tty((0, 1, 2)), 'terminal', 'Windows, interactive')
    eq(tty((2,)), 'terminal', 'Windows, only stderr is a terminal')
    eq(tty(()), 'no tty', 'Windows, not interactive')
    eq(tty((1, 2), ttyname=lambda fd: f'/dev/pts/{fd}'), '/dev/pts/1', 'Unix, the first tty\'s name')
    eq(tty((0, 1), ttyname=unnamed_stdin), '/dev/pts/1', 'Unix, a tty with no name: the next one')
    eq(tty((), ttyname=unnamed_stdin), 'no tty', 'Unix, not interactive')


def test_redraw_b890():
    print('B890: with no key the picker and the launcher read their rows again and redraw, keeping the selection')
    first, later = rows(None), [{**r, 'left': 9} for r in rows(None)]
    shown = []
    eq(M.pick_run(first, keys('j', '', 'q'), shown.append, refresh=lambda: later), None, 'no key redraws, q quits')
    eq('4 tasks left' in shown[0] or '2 tasks left' in shown[0], True, 'the first draw shows the old state')
    eq('9 tasks left' in shown[2] and '> 2' in shown[2], True, 'the redraw shows the new state, row 2 still selected')
    shown = []
    M.pick_run(rows(None), keys('j', '', 'q'), shown.append, refresh=lambda: list(reversed(later)))
    eq('> 1  gamma' in shown[2], True, 'the same run stays selected when the order changes')
    row, seen = rows(None)[0], []
    eq(M.launch(row, keys('', 'q'), seen.append, refresh=lambda r: r.update({'left': 7})), 'back', 'q goes back')
    eq('7 tasks left' not in seen[0] and '7 tasks left' in seen[1], True, 'the launcher redraws the row as it is now')


def test_ctrl_c_b889():
    print('B889: Ctrl-C on the picker or the launcher quits with 130, no traceback, the window title given back')

    def key_then_ctrl_c(*ks):
        it = iter(ks)

        def key():
            k = next(it, None)
            if k is None:
                raise KeyboardInterrupt
            return k
        return key
    eq(M.cmd_pick(None, key_then_ctrl_c(), [].append, {}, sessions=lambda: RUNS), 130, 'Ctrl-C on the picker')
    out = io.StringIO()
    with mock.patch.object(M.sys, 'stdout', out):
        code = M.cmd_pick(None, key_then_ctrl_c('2'), None, {}, sessions=lambda: RUNS)
    eq(code, 130, 'Ctrl-C on the launcher')
    text = out.getvalue()
    check(M.TITLE_BACK in text and text.endswith('\n') and 'Traceback' not in text, 'the title is written back', text[-200:])


def test_stop_outside_repo_b966():
    print('B966: stop outside a repository finds the run that is up')
    from agent_runner import stop_where as SW
    up = lambda n, u: {'root': Path(f'/tmp/b966/{n}'), 'name': n, 'run': {'up': u}, 'rows': []}
    p, why = SW.pick_run_up([up('alpha', True), up('beta', False)])
    eq(p['name'], 'alpha', 'one run up: that one')
    p, why = SW.pick_run_up([up('alpha', True), up('beta', True)])
    eq((p, 'alpha' in why and 'beta' in why and 'stop <project>' in why), (None, True), 'several: list them, ask a name')
    eq(SW.pick_run_up([up('alpha', True), up('beta', True)], 'beta')[0]['name'], 'beta', 'a name picks one')
    eq(SW.pick_run_up([up('beta', False)]), (None, 'no run is up on this device'), 'none: says so')
    went, sent = [], []
    with mock.patch.object(M, 'device_sessions', lambda: [up('alpha', True)]), \
            mock.patch('agent_runner.state.try_init', lambda: False), \
            mock.patch('agent_runner.state.init', lambda: None), mock.patch.object(M.os, 'chdir', went.append), \
            mock.patch.object(M.stop_now, 'command', lambda w: sent.append(w) or 0):
        eq(M.cmd_stop(['--force']), 0, 'stop --force from outside a repository stops the one run')
    eq((went, sent), ([Path('/tmp/b966/alpha')], ['']), 'in its checkout, with the same flags')
    with mock.patch.object(M, 'device_sessions', lambda: []), mock.patch('agent_runner.state.try_init', lambda: False):
        eq(M.cmd_stop([]), 1, 'none up: fails')


def test_take_back_interrupted_b1328a():
    print('B1328a: an interrupted take_back, or a failed removal, leaves no take worktree')
    from agent_runner import cmds as CM
    for how in ('interrupt', 'removal fails once'):
        tmp = Path(tempfile.mkdtemp())
        d = tmp / 'take-X1'
        removed, tries = [], []

        def wt(name, branch):
            d.mkdir()
            return d

        def rm(p, *flags, **kw):
            tries.append(p)
            if how == 'removal fails once' and len(tries) == 1:
                return mock.Mock(returncode=1)
            import shutil
            shutil.rmtree(p, ignore_errors=True)
            removed.append(p)
            return mock.Mock(returncode=0)

        def request(*a, **k):
            if how == 'interrupt':
                raise KeyboardInterrupt
            return None
        with mock.patch.object(CM.P, 'run_on', lambda c, t: True), mock.patch.object(CM, 'worktree', wt), \
                mock.patch.object(CM.P, 'request', request), mock.patch.object(CM, 'remove_worktree', rm), \
                mock.patch.object(CM.P, 'channel', lambda c, n: tmp), \
                mock.patch.object(CM, 'git', lambda *a, **k: mock.Mock(returncode=0, stdout='')):
            try:
                CM.take_back('X1', 1, 'main')
            except KeyboardInterrupt:
                pass
        eq(d.exists(), False, f'{how}: no take worktree left')


if __name__ == '__main__':
    raise SystemExit(report([test_attach_routes, test_run_view_posts_keys, test_list_two_projects,
                             test_attach_number, test_windows_hidden_consoles, test_picker_rows, test_picker_keys,
                             test_launcher_actions, test_launcher_not_up_f402a,
                             test_launcher_no_tui_f402a, test_picker_colours, test_copy_link_fallbacks,
                             test_copy_link_daemon_b153, test_launcher_back_b153,
                             test_run_facts_https_link, test_bare_not_a_tty, test_started_by_logged,
                             test_started_by_tty_b760, test_redraw_b890, test_ctrl_c_b889,
                             test_stop_outside_repo_b966, test_launcher_local_first_f865a, test_take_back_interrupted_b1328a]))
