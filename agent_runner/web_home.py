"""C45: the run page's web.py, Runner Home's watch on this run's page, and the run's start of it.

A module of its own; `web` re-exports its names."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from urllib.parse import urlsplit

from agent_runner import page_https
from agent_runner import state as S
from agent_runner import ui_model as U
from agent_runner.web_urls import LOCAL, closed_line, only_here, open_bind, own_links, page_url, page_urls, shown_links, site_urls, url_file, web_token


def _serve(*a, **k):
    from agent_runner import web  # web imports this module, so it is read when called
    return web.serve(*a, **k)




def home_installed() -> bool:
    """F94: is Runner Home set up on this machine (`home install`, no `uninstall` since)?"""
    try:
        from agent_runner.home import home_on
        return home_on()
    except Exception:  # noqa: BLE001 - a run's page never fails over Home
        return False


def home_port() -> int:
    """B146: the port Runner Home serves on (`port` in its registry, 8770), 0 while it is not installed."""
    try:
        if home_installed():
            from agent_runner.home import load_registry
            return int(load_registry()['port'])
    except Exception:  # noqa: BLE001 - a run's page never fails over Home
        pass
    return 0


def home_only() -> bool:
    """F165: is this run's page Runner Home's alone to open? With Home installed, unless the person set `[run]
    web_port` (runner.toml or runner.local.toml) to a port other than Home's own, which is kept for Home."""
    port = home_port()
    return bool(port) and ('web_port' not in S.C.given.get('run', ()) or S.C.run.get('web_port') == port)


def write_urls(srv: WebServer) -> list[str]:
    """Keep the page's own addresses in <notes>/web.url (Home reads the port and token there): returns them."""
    port = srv.server_address[1]
    urls = ([page_url(port, srv.token, 'localhost')] if own_here(srv) else [page_url(port, srv.token, LOCAL)]) \
        if srv.private() else page_urls(port, srv.token)
    if not srv.private() and fell_back() == port and (host := page_https.tailnet_host()):
        urls.insert(1, page_url(port, srv.token, host))
    url_file().write_text('\n'.join(urls) + '\n', encoding='utf-8')
    return urls


def own_here(srv: WebServer) -> bool:
    """F454a: is `srv` on 127.0.0.1 because `[run] web_open = 'here'`, not for Runner Home (none is installed)? Then its
    localhost link, with its key, is the page's address."""
    return srv.private() and only_here() and not home_installed()


def fell_file() -> Path:
    return S.C.notes('web.fell')


def fell_note() -> tuple[int, int]:
    """B844: (`[run] web_port` that was taken, the port the page is on instead for every interface); (0, 0): none."""
    try:
        asked, got = fell_file().read_text(encoding='utf-8').split()
        return int(asked), int(got)
    except (OSError, ValueError):
        return 0, 0


def fell_back() -> int:
    """B844: the port the page was last put on because web_port was taken, 0 when it was not."""
    return fell_note()[1]


class HomeWatch:
    """F165: while a run is up, what Runner Home does to its page. `look` every HOME_LOOK s: Home installed
    meanwhile: the page leaves its port for 127.0.0.1; on 127.0.0.1 and nothing opens it on two checks in a row
    (a restart of Home is over by then): the run log says so and how to start Home, once, and when it is back."""

    def __init__(self, srv: WebServer, said: str = ''):
        self.srv, self.said, self.missed, self.looks = srv, said, 0, 0

    def look(self) -> None:
        if not self.srv.private():
            own = home_only() or (fell_back() == self.srv.server_address[1] and home_installed())
            if not own or not self.srv.go_private():
                return
            fell_file().unlink(missing_ok=True)
            write_urls(self.srv)
            S.log('run page: Runner Home is installed, so only Home opens it now')
            self.missed = 0
            return
        if own_here(self.srv):  # F454a: the page is this machine's own, not Home's
            return
        self.looks += 1
        if self.looks % HOME_CHECK:
            return
        from agent_runner.home import site_links, why_closed
        if urls := site_links(S.C.root, https=lambda port, token: []):
            self.missed = 0
            if self.said:
                self.said = ''
                S.log(f'run page: {" or ".join(shown_links(urls, []))}')
            return
        self.missed += 1
        if self.missed >= 2 and (why := why_closed(S.C.root)) != self.said:
            self.said = why
            S.log(f'run page: {why}')

    def loop(self) -> None:
        while not self.srv.stopped.wait(HOME_LOOK):
            try:
                self.look()
            except Exception as e:  # noqa: BLE001 - the run goes on whatever Home does
                S.log(f'run page: looking for Runner Home failed ({type(e).__name__}: {e})')


HOME_LOOK = 2.0  # s between two looks (Home's install waits 8 s for its port)
HOME_CHECK = 10  # looks between two checks that Home opens the page


def serve_again(port: int) -> WebServer | None:
    """F402b1: the page on 127.0.0.1 at the `port` the page-only process had it on, so a page open there reconnects;
    None when there was none (0) or it cannot be had."""
    try:
        return _serve(web_token(), port, LOCAL) if port else None
    except OSError:
        return None


def serve_open(was: int, port: int) -> WebServer:
    """B844: `[run] web_port` (`port`) is taken and Runner Home is not installed: the page for every interface, on the
    port the page-only process had it open on (`was`, 0: none), else the next free one, else any."""
    for p in (*([was] if was else []), *page_https.next_ports(port)):
        try:
            return _serve(web_token(), p, open_bind())
        except OSError:
            continue
    return _serve(web_token(), 0, open_bind())


def start_web(only: bool = False) -> WebServer | None:
    """The run's start: serve the page when `[run] web` is on (the run log gets its address), else nothing.
    F165: on `[run] web_port` for every interface, but with Runner Home installed (`home_only`, or that port taken by
    another) on 127.0.0.1 for Home alone: no project is on a port of its own unless the person set one.
    B844: without Home, that port taken, on the next free one (`serve_open`) for every interface; a run that takes
    such a page back from the page-only process keeps its port.
    A port in use costs the page, not the run. AGENT_RUNNER_NO_WEB=1 (the test suites) turns it off too.
    F402b1: `only`: the page-only process serves it; a run takes the page over from one that does."""
    from agent_runner import page_only
    was = 0 if only else page_only.take_over()
    url_file().unlink(missing_ok=True)
    fell = fell_note()
    fell_file().unlink(missing_ok=True)
    r = S.C.run
    if not r.get('web', True) or os.environ.get('AGENT_RUNNER_NO_WEB'):
        page_https.left_over()
        return None
    if not only:  # F546: Home's page lists every run on this device
        from agent_runner.config import main_checkout
        from agent_runner.home import note_run
        try:
            note_run(main_checkout(Path(S.C.root)))
        except (OSError, SystemExit):
            pass
    from agent_runner.ui_model import SETTINGS_AT, settings_start
    if not only and not SETTINGS_AT[0]:  # F202a: a run took it as it read its settings
        settings_start()  # F166
    port = int(r.get('web_port', 8770))
    srv, why, only_home = None, '', home_only()
    home = only_home or home_installed()
    if only_home:  # B146: Home's port is Home's, even while Home is not up yet
        if 'web_port' in S.C.given.get('run', ()):
            why = 'Runner Home is installed, so its port is kept for it'
    else:
        try:  # B844: the port a page open now is on, when it is there only because this web_port was taken
            srv = _serve(web_token(), was, open_bind()) if was and fell == (port, was) and not home else None
        except OSError:
            pass
        try:
            srv = srv or _serve(web_token(), port, open_bind())
        except OSError as e:
            why = f'port {port} is taken ({e})'
    if srv is None:
        try:
            srv = (serve_again(was) or _serve(web_token(), 0, LOCAL)) if home else serve_open(was if was == fell[1] else 0, port)
        except OSError as e2:
            S.log(f'run page: cannot serve it ({e2}); set [run] web_port, or web = false')
            page_https.left_over()
            return None
        if why:
            S.log(f'run page: {why}, so ' + ('only Runner Home opens it' if srv.private() else
                                           f'it is on port {srv.server_address[1]}'))
    if (not srv.private() or own_here(srv)) and srv.server_address[1] != port and port:
        fell_file().write_text(f'{port} {srv.server_address[1]}\n', encoding='utf-8')
    urls = own_links(write_urls(srv))
    if r.get('web_https', False) and not srv.private():  # F96
        srv.https = page_https.https_on(srv.server_address[1])
    else:
        page_https.left_over()
    # B129: the run log names a Tailscale Serve https address first too (the mic needs https); web.url stays http.
    # B146: the device site's /p/KEY/ address first when one routes this project
    site = site_urls()
    shown = shown_links(site, urls)
    # B815b: the localhost link is Home's then, still the last
    own = [x for x in (shown_links([], urls) if site else []) if x not in shown and urlsplit(x).hostname != 'localhost']
    shown = shown[:-1] + own + shown[-1:] if site else shown
    closed = '' if shown else closed_line()
    S.log(f'run page: {" or ".join(shown) or closed}' +
          ('' if U.find_ttyd() else ' (ttyd is not installed, so a chat cannot show its session)'))
    threading.Thread(target=HomeWatch(srv, closed).loop, name='run-page-home', daemon=True).start()
    return srv
