# F822 Tray icon on Windows

Added agent_runner/tray_windows.py: Shell_NotifyIconW via ctypes, a hidden window for the callback, CreateIcon from
the Linux icon's ring (ARGB to BGRA), TrackPopupMenu with the same `tray.menu_items`/`menu_do`, a timer for polling,
re-adds the icon on TaskbarCreated (Explorer restart). Popup opens Edge/Chrome `--app=` (found on PATH or install
dirs), else the default browser. `tray.main` calls it on Windows (small edit outside the listed files, needed to reach it).
Tests: tests/test_tray_windows.py covers the plain parts and the loop with a fake Win32 side.

**Not verified**
- The ctypes Win32 side on real Windows: no Windows machine here (only Linux desktop and t490 on Omarchy).
