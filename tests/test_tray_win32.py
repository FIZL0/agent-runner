"""T168: the Windows tray's real ctypes side (tray_windows.Win32) driven through a fake ctypes.windll.

No Windows PC or Wine here, so a fake user32/shell32/kernel32 stands in for Windows: the real Win32 class
builds its structures, registers its window procedure, and the test sends it the messages Explorer sends.

    python3 tests/test_tray_win32.py
"""
from __future__ import annotations

import ctypes

from _check import check, eq, report

from agent_runner import tray as T  # noqa: E402
from agent_runner import tray_windows as W  # noqa: E402

SNAP = {'up': True, 'project': 'demo', 'slots': 2, 'run': {'state': 'Running', 'paused': False},
        'sessions': [], 'needs': []}


class Fn:
    """One fake DLL function: records its calls, takes argtypes/restype like ctypes does."""

    def __init__(self, dll, name):
        self.dll, self.name, self.argtypes, self.restype = dll, name, None, None

    def __call__(self, *args):
        self.dll.calls.append((self.name, args))
        return self.dll.result(self.name, args)


class Dll:
    def __init__(self, results=None):
        self.calls, self.results = [], results or {}

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        f = Fn(self, name)
        object.__setattr__(self, name, f)
        return f

    def result(self, name, args):
        r = self.results.get(name, 1)
        return r(args) if callable(r) else r

    def named(self, name):
        return [a for n, a in self.calls if n == name]


class Windll:
    def __init__(self, pick):
        self.user32 = Dll({'TrackPopupMenu': lambda a: pick[0], 'CreateWindowExW': 77,
                           'RegisterWindowMessageW': 0xC0DE, 'CreatePopupMenu': 5, 'DefWindowProcW': 0})
        self.shell32, self.gdi32, self.kernel32 = Dll(), Dll(), Dll({'GetModuleHandleW': 1})


class FakePopup:
    def __init__(self):
        self.urls = []

    def toggle(self, url):
        self.urls.append(url)

    def close(self):
        return False


def make(pick):
    had_w, had_f = hasattr(ctypes, 'windll'), hasattr(ctypes, 'WINFUNCTYPE')
    ctypes.windll = Windll(pick)
    if not had_f:
        ctypes.WINFUNCTYPE = ctypes.CFUNCTYPE  # stdcall is cdecl off Windows; same shape
    try:
        api = W.Win32()
    finally:
        dll = ctypes.windll
        if not had_w:
            del ctypes.windll
        if not had_f:
            del ctypes.WINFUNCTYPE
    return api, dll


def test_win32_clicks() -> None:
    pick, acts, pop = [0], [], FakePopup()
    api, dll = make(pick)
    eq(api.hwnd, 77, 'the hidden window is made')
    check(dll.user32.named('RegisterClassW'), 'its window class is registered')
    tr = W.WinTray(api, url_of=lambda: 'http://h/x', snap_of=lambda u: SNAP,
                   act_of=lambda u, n, a: acts.append((n, a)), popup=pop)
    api.tray = tr
    tr.start()
    adds = dll.shell32.named('Shell_NotifyIconW')
    eq(len(adds), 1, 'Shell_NotifyIconW is called once to add the icon')
    eq(adds[0][0], W.NIM_ADD, 'with NIM_ADD')
    nid = ctypes.cast(adds[0][1], ctypes.POINTER(api.NID)).contents if not isinstance(adds[0][1], api.NID) else adds[0][1]
    check(nid.szTip.startswith('demo: Running'), 'the tooltip is in szTip', nid.szTip)
    eq(nid.uCallbackMessage, W.WM_TRAY, 'clicks come back as WM_TRAY')
    eq(dll.user32.named('CreateIcon')[0][1:5], (W.ICON_SIZE, W.ICON_SIZE, 1, 32), 'a 32-bit icon is made')
    # left click: Explorer sends WM_TRAY with lParam WM_LBUTTONUP to the window procedure
    eq(api.proc(77, W.WM_TRAY, 1, W.WM_LBUTTONUP), 0, 'the window procedure takes a left click')
    eq(pop.urls, [T.mini_url('http://h/x')], 'a left click opens the mini run page')
    # right click: the menu is the Linux menu; picking Pause acts on the run
    pick[0] = 4
    api.proc(77, W.WM_TRAY, 1, W.WM_RBUTTONUP)
    labels = [a[3] for a in dll.user32.named('AppendMenuW')]
    ids = [a[2] for a in dll.user32.named('AppendMenuW') if a[2]]
    eq(ids, [i for i, _, _ in T.menu_items(T.look(SNAP)) if i], 'the right-click menu holds the Linux menu items')
    check('Pause' in labels, 'Pause is in the menu', labels)
    check(dll.user32.named('TrackPopupMenu'), 'the menu is shown at the cursor')
    check(dll.user32.named('DestroyMenu'), 'and freed after')
    eq(acts, [('run_control', {'key': 'pause'})], 'the pick Pause acts on the run')
    # nothing picked: nothing happens
    pick[0] = 0
    api.proc(77, W.WM_TRAY, 1, W.WM_RBUTTONUP)
    eq(len(acts), 1, 'closing the menu with no pick does nothing')
    # Explorer restarted: the icon comes back
    api.proc(77, 0xC0DE, 0, 0)
    eq(dll.shell32.named('Shell_NotifyIconW')[-1][0], W.NIM_ADD, 'TaskbarCreated adds the icon again')
    tr.stop()
    eq(dll.shell32.named('Shell_NotifyIconW')[-1][0], W.NIM_DELETE, 'stop removes the icon')


if __name__ == '__main__':
    raise SystemExit(report([test_win32_clicks]))
