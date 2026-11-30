"""F114: the viewers of one hidden session (attach.Viewers), and the Windows listener (a token-guarded port), run
on any OS with plat.WINDOWS patched."""
from __future__ import annotations

import json
import select
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402
from agent_runner import attach as A, cmds, plat  # noqa: E402


class Session:
    """A Viewers with a thread, and what it did."""

    def __init__(self, path: Path):
        self.sizes, self.typed = [], []
        self.v = A.Viewers(path, self.typed.append, lambda r, c: self.sizes.append((r, c)), (50, 200))
        threading.Thread(target=self.v.serve, daemon=True).start()


def until(f) -> bool:
    end = time.monotonic() + 10
    while time.monotonic() < end and not f():
        time.sleep(0.02)
    return bool(f())


def test_windows_port(tmp: Path) -> None:
    print('Windows: the shim listens on 127.0.0.1 for clients with its token; attach does not refuse')
    with mock.patch.object(plat, 'WINDOWS', True):
        path = tmp / 'slot9.sock'
        s = Session(path)
        d = json.loads(path.read_text(encoding='utf-8'))
        check(s.v.listener.getsockname()[0] == '127.0.0.1' and len(d['token']) > 20, 'a port on this machine alone, a token', d)
        import socket
        bad = socket.create_connection(('127.0.0.1', d['port']), timeout=5)
        bad.sendall(A.attach_input_frames(b'rm'))
        eq(bad.recv(9), b'', 'a client without the token is sent away')
        quiet = socket.create_connection(('127.0.0.1', d['port']), timeout=5)
        c = A.connect(path)
        c.sendall(A.attach_size_frame(30, 100) + A.attach_input_frames(b'hi'))
        check(until(lambda: s.typed == [b'hi']), 'one with it types', s.typed)
        check(until(lambda: (30, 100) in s.sizes), 'and sizes', s.sizes)
        s.v.out(b'printed')
        c.settimeout(5)
        eq(c.recv(99), b'printed', 'and gets what the session prints')
        check(not select.select([quiet], [], [], 0.2)[0], 'one that sent no token gets nothing')
        check(A.reachable(path), 'reachable')
        s.v.close()
        check(not path.exists() and not A.reachable(path), 'the file goes with the session')
        path.write_text('{"port": 1}', encoding='utf-8')
        check(not A.reachable(path), 'a left-over file is no session')
        with mock.patch.object(cmds, 'init'), mock.patch.object(cmds, 'session_socket', lambda n: path), \
                mock.patch.object(cmds, 'attach_session', lambda p, n: 7):
            eq([cmds.cmd_attach([n]) for n in ('s9', 'c3')], [7, 7], 'attach attaches')


def test_token(tmp: Path) -> None:
    print('Windows: a client that sends no token in time, or a wrong one, is dropped with nothing printed or typed (F146)')
    import socket
    with mock.patch.object(plat, 'WINDOWS', True), mock.patch.object(A, 'TOKEN_WAIT', 1.0):
        path = tmp / 'slot7.sock'
        s = Session(path)
        port, token = s.v.listener.getsockname()[1], s.v.token

        def client(first: bytes = b'') -> socket.socket:
            c = socket.create_connection(('127.0.0.1', port), timeout=10)
            c.sendall(first)
            return c

        def left(c) -> bytes:  # b'' once the shim closed it
            try:
                return c.recv(99)
            except ConnectionError:
                return b''

        good = A.connect(path)
        check(until(lambda: len(s.v.asked) == 1), 'one with the token is in')
        frames = A.attach_size_frame(30, 100) + A.attach_input_frames(b'no')
        bad = [client(A.attach_frame(b'k', t.encode()) + frames) for t in ('', token[:-1], token + 'x', 'x' * len(token))]
        late = [client(), client(A.attach_frame(b'k', token.encode())[:-1])]  # nothing, and all but its last byte
        s.v.out(b'printed')
        eq([left(c) for c in bad + late], [b''] * 6, 'a wrong, a missing and a cut-off token: closed, nothing sent')
        check(until(lambda: len(s.v.clients) == 1) and not s.v.waits, 'none of them is kept')
        eq((s.typed, s.sizes), ([], []), 'nothing they sent was acted on')
        good.sendall(A.attach_input_frames(b'yes'))
        check(until(lambda: s.typed == [b'yes']), 'the one with the token stays past the wait')
        s.v.stop()
        s.v.out(b'last')
        s.v.close()
        check(not path.exists(), 'the file goes first')
        eq(b''.join(iter(lambda: left(good), b''))[-4:], b'last', 'what a session prints as it ends still comes')


def test_sizes(tmp: Path) -> None:
    print("several viewers (B943): the session has the size of the one last active, and its own when they have gone")
    with mock.patch.object(plat, 'WINDOWS', True):
        path = tmp / 'slot8.sock'
        s = Session(path)
        big, small = A.connect(path), A.connect(path)
        big.sendall(A.attach_size_frame(40, 150))
        check(until(lambda: s.sizes[-1:] == [(40, 150)]), 'one viewer: its size', s.sizes)
        small.sendall(A.attach_size_frame(45, 50))
        check(until(lambda: s.sizes[-1:] == [(45, 50)]), 'a phone opens it: the phone size', s.sizes)
        big.sendall(A.attach_input_frames(b'x'))
        check(until(lambda: s.sizes[-1:] == [(40, 150)] and s.typed[-1:] == [b'x']), 'the laptop types: its size back', s.sizes)
        small.sendall(A.attach_frame(b'a', b''))
        check(until(lambda: s.sizes[-1:] == [(45, 50)]), 'the phone is active again (a touch): the phone size', s.sizes)
        big.sendall(A.attach_size_frame(42, 150))
        time.sleep(0.3)
        eq(s.sizes[-1:], [(45, 50)], 'the idle laptop fits again: it does not take the size')
        n = len(s.sizes)
        small.sendall(A.attach_size_frame(1, 2))
        small.sendall(A.attach_input_frames(b'y'))
        check(until(lambda: s.typed[-1:] == [b'y']) and s.sizes[n:] == [], 'typing on the active one, and a folded frame, move nothing',
              s.sizes[n:])
        third = A.connect(path)
        third.sendall(A.attach_size_frame(60, 180))
        check(until(lambda: s.sizes[-1:] == [(60, 180)]), 'a third one opens it: its size', s.sizes)
        third.close()
        check(until(lambda: s.sizes[-1:] == [(45, 50)]), 'it goes: the one active before it has its size back', s.sizes)
        small.close()
        check(until(lambda: s.sizes[-1:] == [(42, 150)]), 'the phone goes: the laptop size, as it fit last', s.sizes)
        big.close()
        check(until(lambda: s.sizes[-1:] == [(50, 200)]), 'the last one goes: its own size', s.sizes)
        s.v.close()


def test_slow_viewer() -> None:
    print('a viewer that takes nothing neither stalls the session nor is dropped: a redraw once it caught up (F206)')
    import socket
    sizes = []
    v = A.Viewers(Path('/nowhere') / 'x.sock', lambda b: None, lambda r, c: sizes.append((r, c)), (50, 200))
    ours, slow = socket.socketpair()
    ours.setblocking(False)
    v.clients[ours] = b''
    started = time.monotonic()
    for _ in range(40):
        v.out(b'x' * 65536)  # far over any socket buffer
    check(time.monotonic() - started < 2 and ours in v.clients, 'it does not hold the session up, and it stays')
    check(ours in v.behind and v.queue == {ours: A.CATCH_UP}, 'what it cannot take is not kept for it')
    v.redrew = -99.0
    v.tick()
    eq(sizes, [], 'no redraw while it takes nothing')
    slow.setblocking(False)

    def read() -> bytes:
        got = b''
        try:
            while d := slow.recv(1 << 20):
                got += d
        except BlockingIOError:
            pass
        return got
    read()
    v.tick()
    eq(sizes, [(49, 200)], 'it reads again: the session draws its whole screen')
    eq(read(), A.CATCH_UP, 'after the end of what was cut off')
    check(not v.behind and not v.queue, 'and it has caught up')
    v.out(b'screen')
    eq(read(), b'screen', 'and it gets what comes next')
    while ours not in v.queue:  # a short stall: nothing is lost
        v.out(b'y' * 8192)
    kept = bytes(v.queue[ours])
    check(0 < len(kept) <= A.QUEUE and ours not in v.behind and v.wait(9) <= A.FLUSH, 'a short stall waits its turn', len(kept))
    read()
    v.tick()
    eq((read(), v.queue), (kept, {}), 'and goes in order')
    while ours not in v.queue:
        v.out(b'z' * 8192)
    v.took[ours] -= A.GONE + 1
    v.tick()
    check(ours not in v.clients and not v.queue, 'one that takes nothing for a minute is gone')
    v.close()


def test_typed() -> None:
    print("Ctrl-b d detaches a terminal; through the run page Ctrl-b is the session's")
    with mock.patch.dict(A.os.environ):
        A.os.environ.pop('AGENT_RUNNER_WEB', None)
        t = A.Typed()
        eq([t.feed(b'a\x02'), t.feed(b'\x02b'), t.feed(b'\x02dz')], [(b'a', False), (b'\x02b', False), (b'', True)], 'a terminal')
        A.os.environ['AGENT_RUNNER_WEB'] = '1'
        eq(A.Typed().feed(b'\x02d'), (b'\x02d', False), 'the run page')


def test_unlogged() -> None:
    print('B916: a redraw for an attaching viewer stays out of the log, however many times one attaches')
    start = b'harness: started session s1\r\n'
    redraw = A.REDRAW_START + b'\x1b[H\x1b[2J\x1b[3J' + start + b'> ' + A.REDRAW_END
    stream = start + b'> ' + redraw * 5 + b'hi\r\n'
    for step in (len(stream), 1, 3, 7):
        u = A.Unlogged()
        log = b''.join(u.feed(stream[i:i + step]) for i in range(0, len(stream), step))
        eq(log, start + b'> hi\r\n', f'read {step} bytes at a time')
        check(log.count(b'started session') == 1, 'the start line once')
    u = A.Unlogged()
    eq([u.feed(b'a\x1b]77'), u.end()], [b'a', b'\x1b]77'], 'a like start is held, and kept as the session ends')
    u = A.Unlogged()
    eq(u.feed(A.REDRAW_START + b'x' * A.REDRAW_MOST + b'tail'), b'tail', 'a redraw whose end never comes: logged again')


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix='agent-runner-attach-'))
    return report([lambda: test_windows_port(tmp), lambda: test_token(tmp), lambda: test_sizes(tmp), test_slow_viewer, test_typed,
                   test_unlogged])


if __name__ == '__main__':
    sys.exit(main())
