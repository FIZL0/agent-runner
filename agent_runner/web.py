"""F66: the run page on the web. A run serves it from this machine (`[run] web`, on by default) on
`[run] web_port` (8770), bound to every interface so a phone on the LAN or Tailscale reaches it. F165: one address
for every project: with Runner Home installed (and no web_port set by the person, or that port taken) it listens
on 127.0.0.1 only, on a free port that only Home opens (`start_web`); the link shown is Home's /p/KEY/. B844: without
Home, that port taken, it is on the next free one for every interface.

    GET  /?t=TOKEN               F79: the page (web_page.html), the run app: a chat app over F74's model, light
                                 and dark by the browser's setting, laid out for a phone and a desktop
    GET  /manifest.webmanifest?t=TOKEN, /icon-N.png?t=TOKEN   B179: the app on a Home Screen (home_screen.py)
    GET  /snapshot?t=TOKEN       the run page model's snapshot, as JSON, with the machine's name and each
                                 concept's options (`run_snapshot`)
    GET  /events?t=TOKEN         the same snapshot over server-sent events, sent again whenever it changes
    POST /act?t=TOKEN            {"name": ACTION, "args": {...}}: one of `ui_model.ACTIONS` (plan add, plan edit,
                                 drop, chat, answer, move, run_control, rename_chat, need_chat,
                                 setting_device …; F93 `talk`, the Talk view's words to its own control
                                 session), its result as JSON
    GET  /logins?t=TOKEN         F406a: each model provider, its login (never a secret) and how its terminal's last one
                                 ended (provider_login.Logins.rows); only with the key
    GET  /terminal/login-PROVIDER, /terminal/login-copilot~DOMAIN?t=TOKEN   F406a: `run login` in a terminal, served as
                                 NAME below; only with the key
    GET  /terminal/NAME?t=TOKEN  where slot NAME's (or cN's) own terminal is served by ttyd (`attach NAME`),
                                 started on demand; without one, why (no ttyd, not up), its session link and whether
                                 it can be resumed
    GET  /t/TOKEN/NAME/...       F114: that terminal, ttyd's page and WebSocket, on this address (session_frame.py)
    GET  /live/NAME?t=TOKEN      F170: what session NAME's Claude is doing: its status, mode and background work
                                 (session_now.live)
    GET  /feed/NAME?t=TOKEN      F74: session NAME's transcript as say/you/tool/out entries (`ui_model.feed`)
    GET  /history/NAME?t=TOKEN   F191a: a page of session NAME's whole history, the newest, or &before=MARK, or
                                 &since=MARK (session_history)
    GET  /settings?t=TOKEN       F97: every setting, its value, source and default (`ui_model.settings`)
    GET  /device-settings?t=TOKEN F575: this device's settings file, its values and their source; POST sets one
    GET  /tools?t=TOKEN          F169: every tool and device of the Tools page, with no secret (`devices.page`)
    POST /tools?t=TOKEN          F169: {"op": …}: a device added, edited, tested, its secrets set (`devices.post`); only
                                 over https or loopback, and from this page
    POST /give?t=TOKEN           F175a: {"tid", "values", "confirm"}: Done on a Needs you item with inputs
                                 (`ui_model.need_give`); whether it may hold a secret is the connection's to say
    GET  /task/ID?t=TOKEN        F85: task ID's whole text (`plan ID`), for its row folded open
    GET  /plan-search?q=WORDS&t=TOKEN   F212: the tasks of TODO.md and DONE.md that match (`plan_search.search`)
    GET  /chat-search?q=WORDS&t=TOKEN   F873: the chats, ended ones too, that match (`chat_search.search`)
    GET  /why/ID?t=TOKEN         F162: why a Needs you item waits: its agent's last words (`ui_model.need_why`)
    GET  /shot/DIR/FILE?t=TOKEN  F162: a Needs you item's picture or video (Range too), under <notes>/uploads or <notes>/asks
    GET  /concept/ID?t=TOKEN     F74: concept ID's local page copy (<notes>/concepts/ID.html), sandboxed
    GET  /speech?t=TOKEN         F158: the voices this machine can read Talk's replies with (`speech.voices`)
    POST /speech?t=TOKEN         F158: {"text", "voice"}: that text as a WAV clip (`speech.Speaker`)
    GET  /recorded?t=TOKEN       F161a: whether a clip can be made into words here, and why not (`recorded.engine`)
    POST /recorded?t=TOKEN       F161a: a 16 kHz mono WAV clip, as is: {"ok", "words"} (`recorded.Listener`)
    GET  /diff/NAME?t=TOKEN      F75: slot NAME's diff so far (`slot_diff`), for its diff tab
    POST /upload?t=TOKEN&name=N  F79: an attachment (the body, as is) kept under <notes>/uploads; its path on this
                                 machine comes back, for the message that hands it to a session
    GET  /speech/install?engine=E; POST /speech/install {"engine"}   F521: Kokoro or Whisper installed from Talk (speech_install.py)
    GET  /sw.js, /push/key; POST /push/subscribe, /push/seen   F524: Web Push for Needs you (web_push.py)

Every request carries the token (`?t=`, or an `X-Token` header): the page can type into sessions, so one without
it is refused. The token is made once per project (<notes>/web.token) and printed by `status` and in the run
log with the page's address. Standard library only; ttyd is optional (a chat says how to install it).
"""

from __future__ import annotations

import hashlib
import hmac
import html
import json
import os
import re
import secrets
import shutil
import socket
import subprocess as sp
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from agent_runner import devices, home_screen, login_hold, need_detail, page_https, plan_search, plat, provider_login, recorded, session_frame, session_history, session_now, session_theme, speech, trust, watch
from agent_runner import state as S
from agent_runner import ui_model as U
from agent_runner import web_actions  # noqa: F401  F460a: its actions join U.ACTIONS
from agent_runner import web_push  # F524
from agent_runner import web_scheduled  # noqa: F401  F595: its actions join U.ACTIONS
from agent_runner import web_followups  # noqa: F401  F875: its actions join U.ACTIONS
from agent_runner import chat_search_deep  # noqa: F401  F874: Search deeper joins U.ACTIONS
from agent_runner import web_lanes  # noqa: F401  F773: its action joins U.ACTIONS
from agent_runner import speech_install  # F521
from agent_runner import passkey  # F528
from agent_runner import access  # F525a
from agent_runner import embed  # F631
from agent_runner import web_lab  # F709
from agent_runner import web_toolpage  # B1164
from agent_runner import in_use  # F736
from agent_runner import sudo_steps  # F797
from agent_runner import web_goal  # noqa: F401  F606b: goal_new and goal_list join U.ACTIONS
from agent_runner import web_review  # noqa: F401  F444c: pitch_ask and pitch_better join U.ACTIONS

# C45: the code is in files by area, each run in this module's own namespace in this order (the names are one
# module's, as before the split: a test's `W.X = v` reaches all of it). Put new code in the file of its area, not in this
# one: web_urls (page file, token, addresses), web_pick (F138 option buttons), web_session (a session's socket, live,
# resume), web_acts (ActsOnce, talk), web_terminal (diff, ttyd), web_snapshot (the snapshot and its extras, chat order),
# web_commands (slash commands), web_upload; then the Handler and the server stay here; web_home (Runner Home's watch,
# start_web) is run after them.
# C80a: web_urls, web_pick, web_session, web_acts and web_terminal are modules of their own; their names are re-exported
# here (`web.X` still works for callers) and they import each other, not this namespace.
from agent_runner.web_urls import *  # noqa: F401,F403,E402
from agent_runner.web_pick import *  # noqa: F401,F403,E402
from agent_runner.web_session import *  # noqa: F401,F403,E402
from agent_runner.web_acts import *  # noqa: F401,F403,E402
from agent_runner.web_terminal import *  # noqa: F401,F403,E402
from agent_runner.web_snapshot import *  # noqa: F401,F403,E402
from agent_runner.web_commands import *  # noqa: F401,F403,E402
from agent_runner.web_upload import *  # noqa: F401,F403,E402
from agent_runner.web_home import *  # noqa: F401,F403,E402


def _run_label() -> str:
    """F555: the repo's name, with its [run] project when several runners share the repo."""
    return S.run_label()


# B838: the keep-alive is a named event, so the page can tell a quiet stream from a dead one; its data is no snapshot
# and an older page's onmessage never hears it (only unnamed events reach onmessage)
STREAM_PING = b'event: ping\ndata: 1\n\n'

def byte_range(asked: str, size: int) -> tuple[int, int] | None:
    """F445a: the [start, end) of a file of `size` bytes a Range header asks for, (0, 0) when the file has none of
    it; None for the whole file: no Range, several, or one that is malformed."""
    m = re.fullmatch(r'bytes=(\d*)-(\d*)', asked.strip(), re.A)
    if not m or len(asked) > 60 or not (m[1] or m[2]):
        return None
    if not m[1]:
        return (max(0, size - int(m[2])), size) if int(m[2]) and size else (0, 0)
    start, last = int(m[1]), int(m[2]) if m[2] else size
    if last < start:
        return None if m[2] else (0, 0)
    return (start, min(last + 1, size)) if start < size else (0, 0)


class Handler(BaseHTTPRequestHandler):
    server: 'WebServer'
    protocol_version = 'HTTP/1.1'
    keyless = False  # F136: this request came in by its network

    def log_message(self, *a) -> None:  # the run log is not an access log
        pass

    def allowed(self) -> bool:
        q = parse_qs(urlsplit(self.path).query)
        return self.key_ok((q.get('t') or [''])[0])

    def key_ok(self, got: str) -> bool:
        """The run page's key, or, F136, a client on one of `[ui] trusted_networks`."""
        key = bool(got) and hmac.compare_digest(got.encode(), self.server.token.encode())
        self.keyless = not key and trust.lets_in(run_trusted(), self.command, self.client_address[0], self.headers)
        peer, root = self.client_address[0], getattr(S.C, 'root', None)
        if not root or not access.chosen(root):  # F525a: until it is chosen, [run] web_open's bind is the only bar
            return key or self.keyless
        # F525a: the sign-in mode, for the client behind this machine's proxy
        who = trust.client(peer, self.headers) if self.headers.get('X-Forwarded-For') else peer
        if not access.lets_in(access.mode(root), who, key, self.keyless):
            self.keyless = False
            return False
        return key or self.keyless

    def end_headers(self) -> None:
        if self.keyless:  # F136: with no key, only its own pages may frame it
            self.send_header('X-Frame-Options', 'SAMEORIGIN')
        super().end_headers()

    def send(self, code: int, body: bytes | str, ctype: str = 'application/json; charset=utf-8') -> None:
        data = body.encode('utf-8') if isinstance(body, str) else body
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        self.wfile.write(data)

    def refuse(self) -> None:
        self.send(403, json.dumps({'ok': False, 'out': 'the run page needs its token: open the address '
                                   '`status` prints (…/?t=TOKEN)'}))

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        in_use.touch()  # F736: the run page in use keeps the run at normal priority
        if path == '/pick':  # F138: its own one-use code, not the page's token
            q = parse_qs(urlsplit(self.path).query)
            code, said = pick(*((q.get(k) or [''])[0] for k in ('id', 'o', 'k')))
            return self.send(code, pick_page(code, said), 'text/html; charset=utf-8')
        if path.startswith('/t/'):
            return self.session(path)
        if embed.route(self, 'GET', path):  # F631: its own keys; connect asks the page's key itself
            return
        if web_toolpage.route(self, 'GET', path):  # B1164: the token, or the tool page's cookie
            return
        if passkey.PASSKEYS_ON and path == '/passkey/signin':  # F528: before the token check, as it is how one gets the token
            return self.send(200, json.dumps(self.server.passkeys().signin_options(self.rp_id())))
        if not self.allowed():
            if passkey.PASSKEYS_ON and path in ('/', '/index.html'):  # F528: the sign-in page
                return self.send(403, passkey.SIGNIN_HTML, 'text/html; charset=utf-8')
            return self.refuse()
        if passkey.PASSKEYS_ON and path == '/passkey/register':  # F528
            return self.refuse() if self.keyless else self.send(200, json.dumps(
                self.server.passkeys().register_options(self.rp_id(), self.run_name())))
        if web_lab.route(self, 'GET', path):  # B1310: /lab/open, agent-lab's tailnet address
            return
        if path == '/access':  # F525a: the sign-in mode, and whether to ask it
            root = S.C.root if S.C else None
            return self.send(200, json.dumps({'ok': True, 'mode': access.mode(root), 'modes': list(access.MODES),
                                              'ask': bool(root) and not access.chosen(root)}))
        if path in ('/', '/index.html'):
            return session_frame.send_app(self, page_html())  # B769a
        if path == '/' + home_screen.MANIFEST:  # B179
            try:
                name = S.project() and _run_label()
            except Exception:  # noqa: BLE001 - no project initialised: the default name
                name = ''
            return self.send(200, home_screen.manifest(name or 'agent-runner', self.server.token),
                             home_screen.MANIFEST_TYPE)
        if png := home_screen.icon_at(path):
            return self.send(200, png, 'image/png')
        if path == '/sw.js':  # F524
            return self.send(200, web_push.SW_JS, 'text/javascript; charset=utf-8')
        if path == '/push/key':  # F524: the public half only
            return self.send(200, json.dumps({'ok': True, 'key': self.server.pusher().public()}))
        if path == '/goals':  # F606b: Home's Goals list, read without an action
            return self.send(200, json.dumps(web_goal.goal_list(), ensure_ascii=False))
        if path == '/https-offer':  # F671: the quiet Tailscale note, only while there is no https link
            from agent_runner.https_offer_actions import offer_actions  # B1047b: with its action
            return self.send(200, json.dumps(offer_actions(self.server.server_address[1])))
        if path == '/page-links':  # F710: the page's addresses, for the Tools page
            from agent_runner.page_links import links
            return self.send(200, json.dumps(links()))
        if path == '/snapshot':
            return self.send(200, self.server.snaps.get())
        if path == '/events':
            return self.events()
        if path == '/commands':
            of = (parse_qs(urlsplit(self.path).query).get('s') or [''])[0]
            return self.send(200, json.dumps(slash_commands(of), ensure_ascii=False))
        if path.startswith('/live/'):  # F170
            return self.send(200, json.dumps(U.with_task_counts(session_now.live(path.split('/')[2])), ensure_ascii=False))  # F192d1: counts
        if path.startswith('/terminal/'):
            name = path.split('/')[2]
            login = provider_login.is_login(name)  # F406a: its whole rest is the name, so a domain's path is refused
            if self.keyless and (login or name == session_frame.LOGIN):  # F126b
                return self.refuse()
            return self.send(200, json.dumps(self.server.terms.open(path[len('/terminal/'):] if login else name)))
        if path == '/logins':  # F406a
            return self.refuse() if self.keyless else self.send(200, json.dumps(
                {'ok': True, 'providers': self.server.terms.logins.rows()}, ensure_ascii=False))
        if path.startswith('/feed/'):
            return self.send(200, json.dumps(U.feed(path.split('/')[2]), ensure_ascii=False))
        if path.startswith('/history/'):  # F191a
            q = parse_qs(urlsplit(self.path).query)
            return self.send(200, json.dumps(session_history.asked(path.split('/')[2], q), ensure_ascii=False))
        if path == '/device-settings':  # F575: this device's settings file and each value's source
            from agent_runner import device_settings as DS
            try:
                return self.send(200, json.dumps({'ok': True, **DS.device_report(S.ROOT)}, ensure_ascii=False, default=str))
            except Exception as e:  # noqa: BLE001 - a file that does not read: say so
                return self.send(200, json.dumps({'ok': False, 'out': f'The device file does not read: {e}'}))
        if path == '/settings':  # F97
            return self.send(200, json.dumps(U.settings(), ensure_ascii=False, default=str))
        if path == '/tools':  # F169
            try:
                got = devices.page(S.C, devices.channel(self.client_address[0], self.headers, False, behind=True))
            except Exception as e:  # noqa: BLE001 - an answer, so the page says why
                got = {'ok': False, 'out': f'The tools could not be read ({type(e).__name__}).'}
            return self.send(200, json.dumps(got, ensure_ascii=False))
        if path == '/speech':  # F158
            return self.send(200, json.dumps(speech.voices()))
        if path == '/recorded':  # F161a
            return self.send(200, json.dumps(recorded.engine()))
        if path == '/speech/install':  # F521: ?engine=kokoro|whisper
            eng = (parse_qs(urlsplit(self.path).query).get('engine') or ['kokoro'])[0]
            return self.send(200, json.dumps(self.server.installs.get(eng)))
        if path.startswith('/task/'):  # F85
            got = U.task_text(path.split('/')[2])
            if got.get('ok'):  # F509: what its agent said it did when it finished, '' for none
                from agent_runner import done as D
                got['writeup'] = D.writeup(S.C, got['id'])
            return self.send(200, json.dumps(got, ensure_ascii=False))
        if path == '/plan-search':  # F212
            words = (parse_qs(urlsplit(self.path).query).get('q') or [''])[0]
            return self.send(200, json.dumps(plan_search.search(words), ensure_ascii=False))
        if path == '/chat-search':  # F873
            from agent_runner import chat_search
            words = (parse_qs(urlsplit(self.path).query).get('q') or [''])[0]
            return self.send(200, json.dumps(chat_search.search(words), ensure_ascii=False))
        if path.startswith('/why/'):  # F162
            return self.send(200, json.dumps(U.need_why(path.split('/')[2]), ensure_ascii=False))
        if path.startswith('/shot/'):  # F162
            return self.shot(unquote(path[len('/shot/'):]))
        if path.startswith('/diff/'):
            return self.send(200, json.dumps(slot_diff(path.split('/')[2]), ensure_ascii=False))
        if path.startswith('/concept/'):
            return self.concept(path.split('/')[2])
        self.send(404, json.dumps({'ok': False, 'out': f'no such page: {path}'}))

    def rp_id(self) -> str:
        """F528: the address the page was opened at, without its port: a passkey's site."""
        host = (self.headers.get('X-Forwarded-Host') or self.headers.get('Host') or '').split(',')[0].strip().lower()
        return host.rsplit(':', 1)[0] if host.count(':') == 1 else host

    def run_name(self) -> str:
        try:
            return S.project() and _run_label() or 'agent-runner'
        except Exception:  # noqa: BLE001 - no project initialised
            return 'agent-runner'

    def passkey(self, path: str) -> None:
        """F528: a passkey kept (signed in), or a sign-in with one answered with the page's address."""
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 65536)) or b'{}')
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self.send(400, json.dumps({'ok': False, 'out': 'bad request'}))
        keys = self.server.passkeys()
        if path == '/passkey/signin':
            if keys.signin(self.rp_id(), body):
                return self.send(200, json.dumps({'ok': True, 'url': f'/?t={self.server.token}'}))
            return self.send(403, json.dumps({'ok': False, 'out': 'That passkey was not accepted: sign in with '
                                              'the address `status` prints, then add a passkey in Settings.'}))
        if not self.allowed() or self.keyless:
            return self.refuse()
        self.send(200, json.dumps(keys.register(self.rp_id(), body, str(body.get('label') or ''))))

    def do_OPTIONS(self) -> None:  # F631: a site's preflight for /embed/task
        if not embed.route(self, 'OPTIONS', urlsplit(self.path).path):
            self.send(405, json.dumps({'ok': False}))

    def do_POST(self) -> None:
        in_use.touch()  # F736
        if passkey.PASSKEYS_ON and urlsplit(self.path).path in ('/passkey/signin', '/passkey/register'):  # F528
            return self.passkey(urlsplit(self.path).path)
        if embed.route(self, 'POST', urlsplit(self.path).path):  # F631
            return
        if web_toolpage.route(self, 'POST', urlsplit(self.path).path):  # B1164
            return
        if not self.allowed():
            self.unread()
            return self.refuse()
        if urlsplit(self.path).path == '/https-offer/on':  # B1047b: Turn on https
            from agent_runner.https_offer_actions import turn_on
            return self.send(200, json.dumps(turn_on(self.server.server_address[1])))
        if urlsplit(self.path).path == '/access':  # F525a: set the sign-in mode; with the key only
            return self.access_set()
        if urlsplit(self.path).path == '/upload':
            return self.upload()
        if urlsplit(self.path).path == '/speech/install':  # F521
            return self.speech_install()
        if urlsplit(self.path).path == '/speech':
            return self.speech()
        if urlsplit(self.path).path == '/recorded':
            return self.recorded()
        if urlsplit(self.path).path == '/tools':
            return self.tools()
        if urlsplit(self.path).path == '/give':
            return self.give()
        if urlsplit(self.path).path == '/sudo-steps':  # F797
            return self.sudo_steps()
        if urlsplit(self.path).path in ('/push/subscribe', '/push/seen'):  # F524
            return self.push(urlsplit(self.path).path)
        if urlsplit(self.path).path == '/queue':
            return self.queue()
        if urlsplit(self.path).path == '/device-settings':  # F575
            return self.device_set()
        if urlsplit(self.path).path != '/act':
            return self.send(404, json.dumps({'ok': False, 'out': 'POST goes to /act, /give, /queue, /upload, /speech, /recorded or /tools'}))
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            name, args = str(body.get('name', '')), body.get('args') or {}
            cid = str(body.get('cid') or '')[:80]  # F137: the outbox's client id
            if not isinstance(args, dict):
                raise ValueError('args must be an object')
            if name == 'chat_to' and body.get('hold'):  # B158: beside args, so a run older than the page ignores it
                args = {**args, 'wait': False}
        except (ValueError, AttributeError) as e:
            return self.send(400, json.dumps({'ok': False, 'out': f'bad request: {e}'}))
        if name in WEB_REFUSED:
            return self.send(404, json.dumps({'ok': False, 'out': f'no such action on the web: {name}'}))
        def run() -> dict:
            try:
                return save_chat_order(**args) if name == 'chat_order' else U.act(name, **args)
            except TypeError as e:  # F133: chat_order is the web's own action, kept beside the chats it orders
                return {'ok': False, 'code': 2, 'out': f'{name}: {e}', 'argv': []}
            except Exception as e:  # noqa: BLE001 - F137: an answer, so the outbox shows it failed, not a drop
                return {'ok': False, 'code': 1, 'out': f'{name} failed: {e}', 'argv': []}
        r = self.server.once.run(cid, run)
        if r is None:  # F137: a copy of an action still running: the outbox sends it again later
            return self.send(503, json.dumps({'ok': False, 'out': 'that action is still running'}))
        self.server.snaps.fresh()  # B850b: the next snapshot shows what the action changed, sent at once
        if isinstance(r, dict):  # B1299a: the snapshot number the answer follows, and the run's state after it
            r = {**r, 'after_seq': self.server.snaps.__dict__.get('seq', 0)}
            if self.server.snaps.glance:
                try:
                    r['after'] = self.server.snaps.glance()
                except Exception:  # noqa: BLE001 - the answer stands without it
                    pass
        self.send(200, json.dumps(r, ensure_ascii=False))

    def access_set(self) -> None:
        """F525a: POST /access {"mode": everyone|here|invited}: the first-setup answer, or a change from Settings."""
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            if self.keyless or not S.C:
                return self.refuse()
            access.choose(S.C.root, str(body.get('mode', '')))
        except (ValueError, AttributeError, OSError) as e:
            return self.send(400, json.dumps({'ok': False, 'out': str(e)}))
        return self.send(200, json.dumps({'ok': True, 'mode': access.mode(S.C.root)}))

    def push(self, path: str) -> None:
        """F524: a device's push subscription kept, or the page's word that it is in view."""
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 65536)) or b'{}')
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self.send(400, json.dumps({'ok': False, 'out': 'bad request'}))
        p = self.server.pusher()
        if path == '/push/seen':
            p.seen(bool(body.get('visible')))
            return self.send(200, json.dumps({'ok': True}))
        self.send(200, json.dumps(p.subscribe(body.get('subscription') or {})))

    def session(self, path: str) -> None:
        """F114: /t/TOKEN/NAME/REST, session NAME's own terminal (ttyd's page and calls under its path, its WebSocket).
        The token rides in the path, since ttyd's page drops the query."""
        bits = path.split('/', 4)  # ['', 't', TOKEN, NAME, REST]
        if len(bits) < 5 or not self.key_ok(bits[2]):
            return self.refuse()
        name = bits[3]
        if name == session_frame.LOGIN or provider_login.is_login(name):
            # F126b: with the key only, also on a trusted network; its query goes nowhere
            return self.refuse() if self.keyless else session_frame.login_frame(self, self.server.terms, bits[4], name)
        path = f'/t/{self.server.token}/{name}/{bits[4]}'  # the ttyd's own path, whatever key this one had (F136)
        if name.startswith('tool-'):  # F538: the Tools page's terminal, with the key only
            from agent_runner import tools_terminal
            return self.refuse() if self.keyless else tools_terminal.serve(self, bits[4], name)
        if not re.fullmatch(r'[cs]\d+', name):
            return self.send(404, json.dumps({'ok': False, 'out': f'no such session: {name}'}))
        got = self.server.terms.ttyd(name)
        if not got['ok']:
            return self.send(502, f'<pre>{html.escape(got["out"])}</pre>', 'text/html; charset=utf-8')
        query = urlsplit(self.path).query
        session_frame.frame(self, got['port'], path + (f'?{query}' if query else ''), name, frame_look(name))

    def upload(self) -> None:
        """F79: an attachment from the message box: the body as is, `name` in the query (`save_upload`)."""
        try:
            size = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            size = -1
        if size <= 0 or size > UPLOAD_BYTES:
            self.close_connection = True
            return self.send(413 if size > 0 else 400, json.dumps({'ok': False, 'out': (
                f'an attachment is at most {UPLOAD_BYTES // 1024 // 1024} MB' if size > 0 else 'an empty upload')}))
        name = (parse_qs(urlsplit(self.path).query).get('name') or [''])[0]
        try:
            r = save_upload(name, self.rfile.read(size))
        except OSError as e:
            return self.send(500, json.dumps({'ok': False, 'out': f'could not keep the upload: {e}'}))
        self.send(200, json.dumps(r, ensure_ascii=False))

    def unread(self) -> None:
        """F169: a refused request's body may hold a secret. It is read and thrown away (a little of it), and the
        connection closes: left there it would be taken for the next request, and its error would say it back."""
        self.close_connection = True
        try:
            n = int(self.headers.get('Content-Length') or 0)
            if 0 < n <= devices.BODY_MAX:
                self.rfile.read(n)
        except (ValueError, OSError):
            pass

    def tools(self) -> None:
        """F169: a device changed on the Tools page (`devices.post`). Refused unread when it may not carry a secret."""
        try:
            size = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            size = 0
        why = devices.channel(self.client_address[0], self.headers, behind=True)
        if why or not 0 < size <= devices.BODY_MAX or \
                (self.headers.get('Content-Type') or '').split(';')[0].strip().lower() != 'application/json':
            self.unread()
            return self.send(403 if why else 400, json.dumps(devices.refusal(why) if why else
                                                             {'ok': False, 'out': 'bad request'}))
        code, got = devices.post(self.rfile.read(size), S.C)
        self.server.snaps.at = 0.0
        self.send(code, json.dumps(got, ensure_ascii=False))

    def device_set(self) -> None:
        """F575: POST /device-settings {"name": "table.key", "value": text}: set it in this device's settings file."""
        from agent_runner import device_settings as DS
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            DS.set_device(str(body.get('name', '')), str(body.get('value', '')))
        except Exception as e:  # noqa: BLE001 - a bad name or value is the answer, nothing written
            return self.send(400, json.dumps({'ok': False, 'out': f'Not saved: {e}'}))
        self.send(200, json.dumps({'ok': True, **DS.device_report(S.ROOT)}, ensure_ascii=False, default=str))

    def queue(self) -> None:
        """F192d1: a tap on an option with stored tasks: {chat, question, option} queues them once
        (`ui_model.option_queue`), with one chat line and no message to Claude."""
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            args = {k: str(body.get(k) or '') for k in ('chat', 'question', 'option')}
        except (ValueError, AttributeError) as e:
            return self.send(400, json.dumps({'ok': False, 'out': f'bad request: {e}'}))
        try:
            r = U.option_queue(**args)
        except Exception as e:  # noqa: BLE001 - an answer, so the page shows it failed
            r = {'ok': False, 'code': 1, 'out': f'queueing failed: {e}', 'argv': []}
        self.server.snaps.fresh()
        self.send(200, json.dumps(r, ensure_ascii=False))

    def give(self) -> None:
        """F175a: Done on a Needs you item with inputs. `secure` is the connection's (`devices.channel`), never the
        page's own word; text and links go over plain http too. No answer, and no error, holds what was sent."""
        try:
            size = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            size = 0
        why = devices.channel(self.client_address[0], self.headers, behind=True)
        if why == 'origin' or not 0 < size <= devices.BODY_MAX or \
                (self.headers.get('Content-Type') or '').split(';')[0].strip().lower() != 'application/json':
            self.unread()
            return self.send(403 if why == 'origin' else 400, json.dumps(
                devices.refusal(why) if why == 'origin' else {'ok': False, 'out': 'bad request'}))
        try:
            body = json.loads(self.rfile.read(size))
            tid, values = body['tid'], body['values']
            if not isinstance(tid, str) or not isinstance(values, dict):
                raise ValueError('tid or values')
        except (ValueError, KeyError, TypeError, RecursionError):
            return self.send(400, json.dumps({'ok': False, 'out': 'bad request'}))
        try:
            r = U.need_give(tid, values, confirm=body.get('confirm') is True, secure=not why)
        except Exception as e:  # noqa: BLE001 - the type alone: an error's text may hold what was sent
            r = {'ok': False, 'code': 1, 'out': f'that failed on the machine ({type(e).__name__})', 'argv': []}
        self.server.snaps.at = 0.0
        self.send(200, json.dumps(r, ensure_ascii=False))

    def sudo_steps(self) -> None:
        """F797: 'Run them for me' on a Needs you item whose steps hold sudo: {tid, password}. Only over a secure
        connection; the password goes to sudo_steps.run_steps alone and is in no answer, error or log."""
        try:
            size = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            size = 0
        why = devices.channel(self.client_address[0], self.headers, behind=True)
        if why or not 0 < size <= devices.BODY_MAX or \
                (self.headers.get('Content-Type') or '').split(';')[0].strip().lower() != 'application/json':
            self.unread()
            return self.send(403 if why else 400, json.dumps(
                devices.refusal(why) if why else {'ok': False, 'out': 'bad request'}))
        try:
            body = json.loads(self.rfile.read(size))
            tid, pw = body['tid'], body['password']
            if not isinstance(tid, str) or not isinstance(pw, str):
                raise ValueError('tid or password')
        except (ValueError, KeyError, TypeError, RecursionError):
            return self.send(400, json.dumps({'ok': False, 'out': 'bad request'}))
        try:
            r = sudo_steps.run_steps(need_detail.asks_file(tid), pw)
        except Exception as e:  # noqa: BLE001 - the type alone: an error's text may hold the password
            r = {'ok': False, 'out': f'that failed on the machine ({type(e).__name__})', 'steps': [], 'expect': []}
        pw = body = ''  # noqa: F841
        self.send(200, json.dumps(r, ensure_ascii=False))

    def speech(self) -> None:
        """F158: a clip of Talk's reply, made on this machine; the page reads with the browser's own voice when
        none comes."""
        try:
            size = int(self.headers.get('Content-Length') or 0)
            if not 0 < size <= speech.TEXT_MAX * 8:
                self.close_connection = True  # the body stays unread
                raise ValueError('the text is missing or too long')
            body = json.loads(self.rfile.read(size))
            data = self.server.speaker.make(str(body['text']), str(body.get('voice') or ''))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            return self.send(400, json.dumps({'ok': False, 'out': f'bad request: {e}'}))
        except speech.SpeechError as e:
            return self.send(503, json.dumps({'ok': False, 'out': str(e)}))
        self.send(200, data, 'audio/wav')

    def speech_install(self) -> None:
        """F521: {"engine": "kokoro"|"whisper"}: its install started on this machine, once at a time."""
        try:
            size = int(self.headers.get('Content-Length') or 0)
            body = json.loads(self.rfile.read(size)) if 0 < size <= 4096 else {}
            eng = str(body.get('engine') or 'kokoro')
        except (ValueError, TypeError, AttributeError) as e:
            return self.send(400, json.dumps({'ok': False, 'out': f'bad request: {e}'}))
        got = self.server.installs.start(eng)
        self.send(200 if got.get('ok') else 400, json.dumps(got))

    def recorded(self) -> None:
        """F161a: a recorded clip as words, for the page that sent it alone. 413 or 400: the clip is refused; 503: no words, and why."""
        try:
            size = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            size = 0
        if not 0 < size <= recorded.BYTES_MAX:
            self.close_connection = True
            left = size if size <= 4 * recorded.BYTES_MAX else 0  # a little too long: read and thrown away, so the page hears why
            while left > 0 and (got := self.rfile.read(min(left, 1 << 16))):
                left -= len(got)
            return self.send(413 if size > 0 else 400, json.dumps({'ok': False, 'out': (
                f'a clip is at most {recorded.SECONDS_MAX} seconds' if size > 0 else 'the clip is missing')}))
        try:
            words = self.server.listener.read(self.rfile.read(size))
        except recorded.BadClip as e:
            return self.send(400, json.dumps({'ok': False, 'out': str(e)}))
        except speech.SpeechError as e:
            return self.send(503, json.dumps({'ok': False, 'out': str(e)}))
        self.send(200, json.dumps({'ok': True, 'words': words}, ensure_ascii=False))

    def concept(self, cid: str) -> None:
        """F74: a concept's local page copy (`ui_model.concept_copy`), for the page to show inline. Sandboxed:
        it runs as a page of its own origin, so its scripts never reach the run page or its token."""
        f = U.concept_copy(cid)
        if not f:
            return self.send(404, json.dumps({'ok': False, 'out': f'no local copy of concept {cid}\'s page'}))
        from agent_runner import concept_pick  # B981: its /pick links open in place under the sandbox
        data = concept_pick.local_copy(Path(f).read_bytes())
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', 'sandbox allow-scripts')
        self.end_headers()
        self.wfile.write(data)

    def shot(self, src: str) -> None:
        """F162: a Needs you item's picture or video ('uploads/a.png', 'asks/b.mp4'): those of those two folders only.
        F445a: in parts as asked for (Range), which Safari needs to play a video at all."""
        f = need_detail.shot_file(src)
        try:
            h = f.open('rb') if f else None
        except OSError:
            h = None
        if h is None:
            return self.send(404, json.dumps({'ok': False, 'out': 'no such picture or video'}))
        with h:
            size = os.fstat(h.fileno()).st_size
            part = byte_range(self.headers.get('Range') or '', size)
            start, end = part or (0, size)
            self.send_response(416 if start >= end else 206 if part else 200)
            self.send_header('Content-Type', need_detail.shot_type(h.read(need_detail.HEAD)))
            self.send_header('Content-Length', str(end - start))
            self.send_header('Accept-Ranges', 'bytes')
            if part:
                self.send_header('Content-Range', f'bytes {start}-{end - 1}/{size}' if start < end else f'bytes */{size}')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', 'sandbox')  # B1194: an SVG opened by itself runs nothing
            self.end_headers()
            h.seek(start)
            left = end - start
            try:
                while left and (data := h.read(min(left, 1 << 18))):
                    self.wfile.write(data)
                    left -= len(data)
            except OSError:  # the player went away: it seeks by asking again
                left = -1
            if left:
                self.close_connection = True

    def events(self) -> None:
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.close_connection = True
        last, quiet, gen, looked = '', time.monotonic(), -1, 0.0
        try:
            if not self.server.snaps.last and self.server.snaps.glance:  # B1241: up or not, before the first snapshot
                try:
                    glance = json.dumps(self.server.snaps.glance())
                except Exception:  # noqa: BLE001 - the full snapshot follows anyway
                    glance = ''
                if glance:
                    self.wfile.write(f'data: {glance}\n\n'.encode('utf-8'))
                    self.wfile.flush()
            while not self.server.stopped.is_set():
                now_gen = self.server.snaps.changed()
                if now_gen == gen and time.monotonic() - looked < TICK / 2:
                    self.server.stopped.wait(NOW)  # B850b: a done action or a new STATE is seen within NOW
                    continue
                gen, looked = now_gen, time.monotonic()
                snap = self.server.snaps.get()
                if snap != last:
                    self.wfile.write(f'data: {snap}\n\n'.encode('utf-8'))
                    last, quiet = snap, time.monotonic()
                elif time.monotonic() - quiet >= PING:
                    self.wfile.write(STREAM_PING)  # B838: an event the page hears, not a comment
                    quiet = time.monotonic()
                self.wfile.flush()
        except OSError:  # the page went away
            pass


class WebServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != 'nt'  # F165: on Windows it would let two runs share one port

    def __init__(self, token: str, port: int, bind: str = '0.0.0.0', snap=run_snapshot):
        self.token, self.snaps, self.stopped = token, Snapshots(snap, run_glance if snap is run_snapshot else None), threading.Event()
        self.once = ActsOnce(S.C.notes('acts-once.jsonl') if S.C else None)  # F137
        self.speaker = speech.Speaker()  # F158
        self.listener = recorded.Listener()  # F161a
        self.installs = speech_install.Installs()  # F521
        super().__init__((bind, port), Handler)
        self.terms = Terminals(token, self.server_address[1], bind)
        self.moving = threading.Lock()
        self.https = False  # F96: page_https made a Tailscale Serve rule for it
        self._pusher = None  # F524: made on first use

    def pusher(self) -> 'web_push.Pusher':
        """F524: this run's Web Push keys and subscriptions (<notes>/web-push.json)."""
        if self._pusher is None:
            try:
                title = S.project() or 'agent-runner'
            except Exception:  # noqa: BLE001 - no project initialised
                title = 'agent-runner'
            path = S.C.notes(web_push.FILE) if S.C else Path(tempfile.gettempdir()) / f'agent-runner-{web_push.FILE}'
            self._pusher = web_push.Pusher(path, title=title)
        return self._pusher

    def passkeys(self) -> 'passkey.Passkeys':
        """F528: this run's passkeys (<notes>/passkeys.json)."""
        if getattr(self, '_passkeys', None) is None:
            path = S.C.notes(passkey.FILE) if S.C else Path(tempfile.gettempdir()) / f'agent-runner-{passkey.FILE}'
            self._passkeys = passkey.Passkeys(path)
        return self._passkeys

    def private(self) -> bool:
        return self.server_address[0] == LOCAL

    def go_private(self) -> bool:
        """F165: leave the port it listens on for a free one on 127.0.0.1 (Runner Home was installed). What is
        being answered goes on; terminals open again through Home. False when the run is stopping."""
        with self.moving:
            if self.stopped.is_set():
                return False
            # the new one first: with no port to be had, the page stays where it is
            new = socket.create_server((LOCAL, 0))
            if self.https:  # B847: its Serve rule proxies the port Home takes: Home keeps the https address
                self.https = False
                page_https.hand_over()
            self.shutdown()
            self.server_close()
            self.terms.close()
            self.socket, self.server_address = new, new.getsockname()
            self.server_port = self.server_address[1]
            self.terms = Terminals(self.token, self.server_port, LOCAL)
            threading.Thread(target=self.serve_forever, name='run-page', daemon=True).start()
            return True

    def https_off(self) -> None:
        if self.https:
            self.https = False
            page_https.https_off()

    def stop(self) -> None:
        self.stopped.set()
        with self.moving:
            self.https_off()
            self.shutdown()
            self.server_close()
            self.terms.close()
        self.speaker.close()
        self.listener.close()


def serve(token: str, port: int, bind: str = '0.0.0.0', snap=run_snapshot) -> WebServer:
    """Start a run page server in a daemon thread and return it (port 0: any free port)."""
    srv = WebServer(token, port, bind, snap)
    if S.C:  # F524: pushes for Needs you and finished tasks, while a device has subscribed
        threading.Thread(target=web_push.watch, args=(srv.pusher(), srv.snaps.get, srv.stopped),
                         name='web-push', daemon=True).start()
    threading.Thread(target=srv.serve_forever, name='run-page', daemon=True).start()
    return srv


