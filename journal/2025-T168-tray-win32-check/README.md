# T168: check the Windows tray icon (F822) without a Windows PC

Checked with a fake ctypes layer, not Wine: Wine is not installed and `pacman -S wine` needs sudo (password required, none in an unattended session).

Added `tests/test_tray_win32.py`: a fake `ctypes.windll` (user32/shell32/kernel32 recording calls) and `WINFUNCTYPE`=`CFUNCTYPE`, so the real `Win32` class (structures, window class, window procedure callback) runs on Linux. The test sends the window procedure WM_TRAY with WM_LBUTTONUP (opens the mini run page) and WM_RBUTTONUP (AppendMenuW items equal the Linux menu items; picking Pause acts on the run), plus no-pick, TaskbarCreated re-add and stop. All pass.

**Not verified**: real Windows Shell_NotifyIcon drawing, real TrackPopupMenu, the `loop` message pump (GetMessageW) — no Windows PC and no Wine (no sudo to install it).
