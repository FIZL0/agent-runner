"""F822: the Windows tray icon's plain parts (agent_runner/tray_windows.py), with a fake Win32 side.

    python3 tests/test_tray_windows.py
"""
from __future__ import annotations

from _check import check, eq, report

from agent_runner import tray as T  # noqa: E402
from agent_runner import tray_windows as W  # noqa: E402

SNAP = {'up': True, 'project': 'demo', 'slots': 2, 'run': {'state': 'Running', 'paused': False},
        'sessions': [{'name': 's1', 'task': 'F1', 'title': 'Board & page', 'state': 'running', 'minutes': 4}],
        'needs': []}


class FakeApi:
    def __init__(self, pick=0):
        self.calls, self.pick, self.quit_ = [], pick, False

    def make_icon(self, size, a, x):
        self.calls.append(('icon', size, len(a), len(x)))
        return f'icon{len(self.calls)}'

    def notify(self, op, icon, tip):
        self.calls.append(('notify', op, icon, tip))

    def menu(self, spec):
        self.calls.append(('menu', spec))
        return self.pick

    def quit(self):
        self.quit_ = True


class FakePopup:
    def __init__(self):
        self.urls = []

    def toggle(self, url):
        self.urls.append(url)

    def close(self):
        return False


def test_parts() -> None:
    a, x = W.icon_bits(32, (10, 20, 30))
    eq((len(a), len(x)), (4 * 32, 32 * 32 * 4), 'AND mask rows padded to 16 bits, BGRA colour bits')
    argb = T.pixmap(32, (10, 20, 30))
    i = next(j for j in range(0, len(argb), 4) if argb[j] == 255)
    eq(x[i:i + 4], bytes((30, 20, 10, 255)), 'a pixel turns from ARGB to BGRA')
    eq(W.click(W.WM_LBUTTONUP), 'mini', 'left click: the mini run page')
    eq(W.click(W.WM_RBUTTONUP), 'menu', 'right click: the menu')
    eq(W.click(0x0200), None, 'a mouse move does nothing')
    lk = {**T.look(SNAP), 'lines': ['x' * 200]}
    eq(len(W.tip_text(lk)), W.TIP_MAX, 'the tooltip fits szTip')
    spec = W.menu_spec(T.look(SNAP))
    check(any(f == W.MF_SEPARATOR for f, _, _ in spec), 'the menu has separators', spec)
    check((W.MF_STRING, 'Pause', 4) in spec, 'Pause is there and enabled', spec)
    check(any('Board && page' in lab for _, lab, _ in spec), 'an & shows as itself, not a shortcut', spec)
    eq([s[2] for s in spec if s[2]], [i for i, _, _ in T.menu_items(T.look(SNAP)) if i], 'the same menu as Linux')


def test_loop() -> None:
    acts, snaps = [], [SNAP]
    api, pop = FakeApi(pick=4), FakePopup()
    tr = W.WinTray(api, url_of=lambda: 'http://h/x', snap_of=lambda u: snaps[-1], act_of=lambda u, n, a: acts.append((n, a)), popup=pop)
    tr.start()
    eq(api.calls[-1][:2], ('notify', W.NIM_ADD), 'start adds the icon')
    check(api.calls[-1][3].startswith('demo: Running'), 'with its tooltip', api.calls[-1])
    tr.on_tray(W.WM_LBUTTONUP)
    eq(pop.urls, [T.mini_url('http://h/x')], 'a left click toggles the mini run page')
    tr.on_tray(W.WM_RBUTTONUP)
    eq(acts, [('run_control', {'key': 'pause'})], 'the menu pick Pause acts on the run')
    n = len(api.calls)
    tr.refresh()
    eq(len(api.calls), n, 'nothing changed: no redraw')
    snaps.append({**SNAP, 'needs': [{'id': 'F9'}]})
    tr.refresh()
    eq(api.calls[-2][0], 'icon', 'a new state makes its icon once')
    eq(api.calls[-1][1], W.NIM_MODIFY, 'and redraws')
    api.pick = 9
    tr.on_tray(W.WM_RBUTTONUP)
    check(api.quit_, 'Quit ends the loop')
    tr.stop()
    eq(api.calls[-1][1], W.NIM_DELETE, 'stop removes the icon')


if __name__ == '__main__':
    raise SystemExit(report([test_parts, test_loop]))
