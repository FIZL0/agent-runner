"""F822: the tray icon on Windows. `agent-runner tray` there draws the icon in the notification area
(Shell_NotifyIconW through ctypes, no dependency): the same colours and tooltip as on Linux (agent_runner/tray.py's
`look`), a left click opens (or closes) the mini run page, a right click the same menu (`tray.menu_items`/`menu_do`).

The parts that need no Windows (the icon's bits, the tooltip, what a click does) are plain functions, tested on any
system; `Win32` is the thin ctypes side, `WinTray` the loop between them."""
from __future__ import annotations

import shutil
import sys

from agent_runner import tray as T

WM_DESTROY, WM_TIMER, WM_COMMAND, WM_NULL = 0x0002, 0x0113, 0x0111, 0x0000
WM_LBUTTONUP, WM_RBUTTONUP, WM_CONTEXTMENU = 0x0202, 0x0205, 0x007B
WM_TRAY = 0x8000 + 1  # WM_APP + 1: the icon's callback message
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
MF_STRING, MF_GRAYED, MF_SEPARATOR = 0x0, 0x1, 0x800
TPM_RETURNCMD, TPM_NONOTIFY, TPM_RIGHTBUTTON = 0x100, 0x80, 0x2
ICON_SIZE = 32
TIP_MAX = 127  # szTip is WCHAR[128]
WIN_BROWSERS = ('msedge', 'chrome', 'brave', 'chromium')


# ---- plain parts ---------------------------------------------------------------------------------------------

def icon_bits(size: int, tint: tuple[int, int, int]) -> tuple[bytes, bytes]:
    """CreateIcon's two masks: the AND mask (1 bit a pixel, rows padded to 16 bits, all 0: the alpha decides) and the
    colour bits (32-bit BGRA, top row first), from the same ring and dot as the Linux icon."""
    argb = T.pixmap(size, tint)
    bgra = bytearray(len(argb))
    for i in range(0, len(argb), 4):
        a, r, g, b = argb[i:i + 4]
        bgra[i:i + 4] = bytes((b, g, r, a))
    row = ((size + 15) // 16) * 2
    return bytes(row * size), bytes(bgra)


def tip_text(lk: dict) -> str:
    """The tooltip: the title and the running tasks, cut to what the notification area holds."""
    text = '\n'.join([lk['title'], *lk['lines']])
    return text if len(text) <= TIP_MAX else text[:TIP_MAX - 1] + '…'


def click(lparam: int) -> str | None:
    """What a message from the icon means: 'mini' (left click), 'menu' (right click), else None."""
    ev = lparam & 0xFFFF
    return 'mini' if ev == WM_LBUTTONUP else 'menu' if ev in (WM_RBUTTONUP, WM_CONTEXTMENU) else None


def menu_spec(lk: dict) -> list[tuple[int, str, int]]:
    """The right-click menu as AppendMenuW arguments: (flags, label, id)."""
    out = []
    for i, label, on in T.menu_items(lk):
        out.append((MF_SEPARATOR, '', 0) if i == 0 else (MF_STRING | (0 if on else MF_GRAYED), label.replace('&', '&&'), i))
    return out


def which_win(name: str) -> str | None:
    """A Chromium-family browser on Windows: on PATH, or where its installer puts it."""
    found = shutil.which(name)
    if found:
        return found
    import os
    dirs = {'msedge': r'Microsoft\Edge\Application', 'chrome': r'Google\Chrome\Application',
            'brave': r'BraveSoftware\Brave-Browser\Application'}
    if name not in dirs:
        return None
    for root in (os.environ.get('PROGRAMFILES(X86)'), os.environ.get('PROGRAMFILES'), os.environ.get('LOCALAPPDATA')):
        if root:
            p = os.path.join(root, dirs[name], name + '.exe')
            if os.path.isfile(p):
                return p
    return None


class WinPopup(T.Popup):
    """The mini run page in a small app window of Edge or Chrome (else the default browser)."""

    def open(self, url: str) -> str:
        if not url:
            return 'no run is up'
        exe = next((p for p in map(which_win, WIN_BROWSERS) if p), '')
        if not exe:
            import webbrowser
            webbrowser.open(url)
            return 'opened in the browser'
        import subprocess as sp
        w, h = T.POPUP_SIZE
        argv = [exe, f'--app={url}', f'--window-size={w},{h}', '--no-first-run', '--no-default-browser-check']
        if self.data_dir:
            argv.append(f'--user-data-dir={self.data_dir}')
        self.proc = sp.Popen(argv, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        return 'opened'


# ---- the loop ------------------------------------------------------------------------------------------------

class WinTray:
    """The icon's state and what its messages do; `api` draws it (Win32, or a fake in the tests)."""

    def __init__(self, api, url_of=T.page_url, snap_of=T.snapshot, act_of=T.act, popup=None):
        self.api, self.url_of, self.snap_of, self.act_of = api, url_of, snap_of, act_of
        self.popup = popup or WinPopup()
        self.lk, self.icons = T.look({}), {}

    def icon(self, state: str):
        if state not in self.icons:
            self.icons[state] = self.api.make_icon(ICON_SIZE, *icon_bits(ICON_SIZE, T.TINTS[state]))
        return self.icons[state]

    def start(self) -> None:
        self.lk = T.look(self.snap_of(self.url_of()))
        self.api.notify(NIM_ADD, self.icon(self.lk['state']), tip_text(self.lk))

    def refresh(self) -> None:
        lk = T.look(self.snap_of(self.url_of()))
        if lk != self.lk:
            self.lk = lk
            self.api.notify(NIM_MODIFY, self.icon(lk['state']), tip_text(lk))

    def on_tray(self, lparam: int) -> None:
        what = click(lparam)
        if what == 'menu':
            item = self.api.menu(menu_spec(self.lk))
            what = T.menu_do(item, self.lk) if item else None
        if what:
            self.do(what)

    def do(self, what) -> None:
        url = self.url_of()
        if what == 'mini':
            self.popup.toggle(T.mini_url(url))
        elif what == 'page':
            if url:
                import webbrowser
                webbrowser.open(url)
        elif what == 'quit':
            self.api.quit()
        elif isinstance(what, tuple):
            self.act_of(url, *what)
            self.refresh()

    def stop(self) -> None:
        self.api.notify(NIM_DELETE, None, '')
        self.popup.close()


class Win32:  # pragma: no cover - Windows only
    """The ctypes side: a hidden window for the icon's messages, the icon, its menu and the message loop."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self.c, self.w = ctypes, w
        u, s, g, k = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.gdi32, ctypes.windll.kernel32
        self.u, self.s = u, s
        LRESULT = ctypes.c_ssize_t
        self.WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [('style', w.UINT), ('lpfnWndProc', self.WNDPROC), ('cbClsExtra', ctypes.c_int),
                        ('cbWndExtra', ctypes.c_int), ('hInstance', w.HINSTANCE), ('hIcon', w.HICON),
                        ('hCursor', w.HANDLE), ('hbrBackground', w.HBRUSH), ('lpszMenuName', w.LPCWSTR),
                        ('lpszClassName', w.LPCWSTR)]

        class NOTIFYICONDATAW(ctypes.Structure):
            _fields_ = [('cbSize', w.DWORD), ('hWnd', w.HWND), ('uID', w.UINT), ('uFlags', w.UINT),
                        ('uCallbackMessage', w.UINT), ('hIcon', w.HICON), ('szTip', w.WCHAR * 128),
                        ('dwState', w.DWORD), ('dwStateMask', w.DWORD), ('szInfo', w.WCHAR * 256),
                        ('uVersion', w.UINT), ('szInfoTitle', w.WCHAR * 64), ('dwInfoFlags', w.DWORD),
                        ('guidItem', ctypes.c_byte * 16), ('hBalloonIcon', w.HICON)]

        self.NID = NOTIFYICONDATAW
        u.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.DefWindowProcW.restype = LRESULT
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
        u.CreateWindowExW.restype = w.HWND
        u.CreateIcon.argtypes = [w.HINSTANCE, ctypes.c_int, ctypes.c_int, w.BYTE, w.BYTE, ctypes.c_char_p, ctypes.c_char_p]
        u.CreateIcon.restype = w.HICON
        u.CreatePopupMenu.restype = w.HMENU
        u.AppendMenuW.argtypes = [w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR]
        u.TrackPopupMenu.argtypes = [w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID]
        u.DestroyMenu.argtypes = [w.HMENU]
        u.SetForegroundWindow.argtypes = [w.HWND]
        u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u.SetTimer.argtypes = [w.HWND, ctypes.c_size_t, w.UINT, w.LPVOID]
        u.RegisterWindowMessageW.argtypes = [w.LPCWSTR]
        s.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
        k.GetModuleHandleW.restype = w.HMODULE
        del g
        self.inst = k.GetModuleHandleW(None)
        self.tray, self.last = None, None
        self.taskbar_created = u.RegisterWindowMessageW('TaskbarCreated')
        self.proc = self.WNDPROC(self._wndproc)  # kept: ctypes must not free the callback
        wc = WNDCLASSW(lpfnWndProc=self.proc, hInstance=self.inst, lpszClassName='AgentRunnerTray')
        u.RegisterClassW(ctypes.byref(wc))
        self.hwnd = u.CreateWindowExW(0, 'AgentRunnerTray', 'agent-runner tray', 0, 0, 0, 0, 0, None, None, self.inst, None)
        if not self.hwnd:
            raise OSError('could not make the tray window')

    def _wndproc(self, hwnd, msg, wp, lp):
        try:
            if msg == WM_TRAY and self.tray:
                self.tray.on_tray(lp)
                return 0
            if msg == WM_TIMER and self.tray:
                self.tray.refresh()
                return 0
            if msg == self.taskbar_created and self.last:  # Explorer restarted: draw the icon again
                self.notify(NIM_ADD, *self.last)
                return 0
            if msg == WM_DESTROY:
                self.u.PostQuitMessage(0)
                return 0
        except Exception as e:  # noqa: BLE001 - a failed act must not end the icon
            print(f'agent-runner tray: {e}', file=sys.stderr)
            return 0
        return self.u.DefWindowProcW(hwnd, msg, wp, lp)

    def make_icon(self, size: int, and_bits: bytes, xor_bits: bytes):
        return self.u.CreateIcon(self.inst, size, size, 1, 32, and_bits, xor_bits)

    def notify(self, op: int, icon, tip: str) -> None:
        nid = self.NID()
        nid.cbSize, nid.hWnd, nid.uID = self.c.sizeof(self.NID), self.hwnd, 1
        if op != NIM_DELETE:
            nid.uFlags, nid.uCallbackMessage, nid.hIcon, nid.szTip = NIF_MESSAGE | NIF_ICON | NIF_TIP, WM_TRAY, icon, tip
            self.last = (icon, tip)
        self.s.Shell_NotifyIconW(op, self.c.byref(nid))

    def menu(self, spec: list[tuple[int, str, int]]) -> int:
        m = self.u.CreatePopupMenu()
        for flags, label, ident in spec:
            self.u.AppendMenuW(m, flags, ident, label or None)
        pt = self.w.POINT()
        self.u.GetCursorPos(self.c.byref(pt))
        self.u.SetForegroundWindow(self.hwnd)  # else the menu does not close on a click elsewhere
        item = self.u.TrackPopupMenu(m, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON, pt.x, pt.y, 0, self.hwnd, None)
        self.u.PostMessageW(self.hwnd, WM_NULL, 0, 0)
        self.u.DestroyMenu(m)
        return int(item)

    def quit(self) -> None:
        self.u.PostQuitMessage(0)

    def loop(self, tray: WinTray, poll: float) -> int:
        self.tray = tray
        tray.start()
        self.u.SetTimer(self.hwnd, 1, int(poll * 1000), None)
        msg = self.w.MSG()
        while self.u.GetMessageW(self.c.byref(msg), None, 0, 0) > 0:
            self.u.TranslateMessage(self.c.byref(msg))
            self.u.DispatchMessageW(self.c.byref(msg))
        tray.stop()
        self.u.DestroyWindow(self.hwnd)
        return 0


def serve(poll: float = T.POLL) -> int:  # pragma: no cover - Windows only
    """`agent-runner tray` on Windows."""
    api = Win32()
    return api.loop(WinTray(api, popup=WinPopup(T.popup_dir())), poll)
