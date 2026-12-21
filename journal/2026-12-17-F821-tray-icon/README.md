# F821 Tray icon with the mini run page (concept K55, option C)

What I did
- `agent_runner/dbus_wire.py`: a small stdlib D-Bus session bus client (EXTERNAL auth, signature-driven marshalling, calls, signals, a handler for incoming calls). No pystray or other dependency.
- `agent_runner/tray.py`: `agent-runner tray` puts a StatusNotifierItem on the bus with a placeholder ring icon tinted by state (green running, amber needs you, grey paused/off; no app icon has landed), tooltip of running tasks, a com.canonical.dbusmenu right-click menu (tasks, mini/run page, Pause/Go on, Slot +1/-1, New chat, Quit), left click toggles the mini run page window. `--waybar` prints Waybar custom-module JSON (`2▶ 1!`), `--popup` toggles the window once (Waybar on-click).
- Popup: a Chromium-family app window with its own profile (so it is its own process the tray can close); on Hyprland via `hyprctl dispatch exec [float;size;move]`, so no Hyprland config is needed. No Chromium: the default browser.
- `page/193-mini.{js,css}`: the run page at `?mini=1` draws only the mini view from /snapshot and acts through /act (answer, run_control, new_control). Stop is asked in place (second press), no browser dialog.
- cli `tray` command, REFERENCE commands entry, style rule in docs/style/parts.md, glossary term, follow-up F822 for Windows.

Checks
- tests/test_tray.py: wire round trip, look/waybar, URLs and popup argv, the handler with a fake bus, the live session bus (a second connection reads the icon's properties and menu), and the mini page in headless Chromium at 380px (no sideways overflow). Screenshots light and dark looked at.
- Ran the real `agent-runner tray` against this desktop's bus: it registered with Waybar's StatusNotifierWatcher (seen in RegisteredStatusNotifierItems, Id agent-runner). `tray --waybar --once` against the live run printed the right count.

Tried that failed
- First test expectations: innerText is upper-cased by the section CSS; compared case-insensitively.

**Not verified**
- Clicking the icon in Waybar's tray and the popup window actually opening/floating under the bar: needs a person's click on the desktop; I did not open windows on the person's screen from an unattended session.
- KDE / GNOME hosts: not on this machine.
- Windows notification area and macOS: not built (Windows filed as F822).
