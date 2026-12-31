"""F890c: a control session over ACP. With `[run] acp = true` and `[models] control` on a provider with an ACP agent
(acp.PROVIDERS, Copilot's first), `control N` runs this chat client in place of `harness.mjs --chat`.

It is acp.py's client in chat mode: many turns, waiting for the person between them; what the run page types into
its terminal (a bracketed paste and Enter, slots.send_fifo) is queued while a turn is under way and goes in as the
next turn; Escape (the run page's Stop, slots.send_fifo_raw b'\\x1b') cancels the turn (`session/cancel`); an image
path named in a message goes along as an image block when the agent takes images; `<notes>/<sid>.now` says what it
is doing (as harness.mjs's Now: pid, status, queued) for the run page. Pages: the agent runs `run publish-page FILE
--id chat1<hash>` in its shell (the chat brief below tells it how), which makes the runner page under /concept/ID
that the run page shows; asks (DECIDE) and the title stay runner commands as the control brief says. `--resume`
loads the agent's own session (`session/load`). The transcript is acp.Transcript's, where the harness loop keeps
them, so every reader of a control chat's transcript finds it."""
from __future__ import annotations

import base64
import codecs
import hashlib
import json
import os
import queue
import re
import sys
import threading
import time
from pathlib import Path

if __package__ in (None, ''):  # run as a file: python3 agent_runner/acp_control.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_runner import acp

PASTE = re.compile(r'\x1b\[20[01]~')
ABOUT, NOT = 'About your question “', '” (not my answer): '  # as harness.mjs and chat_question.py
IMAGE_TYPES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp'}
IMAGE_MAX = 5 * 1024 * 1024
IMAGE_PATH = re.compile(r'(?:^|[\s`\'"(])((?:/|~/|\./)?[^\s`\'"()]+\.(?:png|jpe?g|gif|webp))\b', re.I)


def on() -> bool:
    """A control session that starts now runs over ACP."""
    from agent_runner import control as K, state
    return acp.on_acp(K.control_model(), state.C.run)


def page_id(sid: str, name: str) -> str:
    """The page id a chat's page `name` gets: the same each time it publishes that name (as harness.mjs)."""
    return 'chat1' + hashlib.md5(f'{sid}/{name}'.encode()).hexdigest()[:8]


def chat_guide(sid: str, runner: str) -> str:
    """What the agent is told on top of the control brief: how to show a page, ask and stop. The chat's pages all
    take one id of its own (page_id(sid, 'page')), each under its own file name."""
    pid = page_id(sid, 'page')
    return (f'\n\n## In this chat\nYou talk with a person over many turns; end each turn with your answer. '
            f'To show the person a page (a report, a concept\'s options), write the HTML to a file with a short name '
            f'(the same name to update a page) and run `{runner} publish-page <file> --id {pid}`: the run page shows '
            f'it under /concept/{pid}. Ask questions and set the title with the runner commands '
            f'the brief names. An image path in a message is attached to it.')


def images_in(text: str, cwd: str) -> list[dict]:
    """ACP image blocks for the image files `text` names (at most 5, each under IMAGE_MAX)."""
    out, seen = [], set()
    for m in IMAGE_PATH.finditer(text):
        p = Path(os.path.expanduser(m.group(1)))
        p = p if p.is_absolute() else Path(cwd) / p
        if p in seen or not p.is_file() or p.stat().st_size > IMAGE_MAX:
            continue
        seen.add(p)
        out.append({'type': 'image', 'mimeType': IMAGE_TYPES[p.suffix.lower()],
                    'data': base64.b64encode(p.read_bytes()).decode()})
        if len(out) == 5:
            break
    return out


class Now:
    """<notes>/<sid>.now, as control_harness.now reads it."""

    def __init__(self, notes: Path, sid: str):
        self.file = Path(notes) / f'{sid}.now'
        self.d = {'pid': os.getpid(), 'sessionId': sid, 'startedAt': int(time.time() * 1000), 'status': '',
                  'statusUpdatedAt': 0, 'queued': 0, 'answers': False}

    def set(self, status: str, queued: list) -> None:
        """`queued`: the messages waiting; answers: one of them is not about the chat's question (F433, as harness.mjs)."""
        about = lambda x: x.startswith(ABOUT) and NOT in x
        self.d.update(status=status, queued=len(queued), answers=not all(about(x) for x in queued),
                      statusUpdatedAt=int(time.time() * 1000))
        try:
            self.file.write_text(json.dumps(self.d), encoding='utf-8')
        except OSError:
            pass

    def gone(self) -> None:
        self.file.unlink(missing_ok=True)


class Inbox:
    """The terminal's input: messages (a paste then Enter, or a plain line) queued; Escape a Stop; None at its end."""

    def __init__(self, stream, stop):
        self.q: queue.Queue = queue.Queue()
        self.stop = stop
        self.changed = lambda: None  # called when a message is queued
        threading.Thread(target=self.read, args=(stream,), daemon=True).start()

    def read(self, stream) -> None:
        buf, paste = '', False
        while True:
            c = stream.read(1)
            if not c:
                break
            buf += c
            if buf.endswith('\x1b[200~'):
                buf, paste = buf[:-6], True
            elif buf.endswith('\x1b[201~'):
                buf, paste = buf[:-6], False
            elif not paste and buf.endswith('\x1b') and self.lone_escape(stream):
                buf = buf[:-1]
                self.stop()
            elif not paste and c in '\r\n':
                text = PASTE.sub('', buf).strip()
                buf = ''
                if text:
                    self.q.put(text)
                    self.changed()
        self.q.put(None)

    def lone_escape(self, stream) -> bool:
        """An Escape key, not the start of a paste mark: a paste mark's next byte is '['."""
        return not getattr(stream, 'peek_esc', lambda: False)()

    def take(self) -> list:
        out = []
        while True:
            try:
                out.append(self.q.get_nowait())
            except queue.Empty:
                return out


class FdTerm:
    """A terminal read one character at a time straight from its file descriptor ('' at its end)."""

    def __init__(self, fd: int):
        self.fd, self.dec = fd, codecs.getincrementaldecoder('utf-8')('replace')

    def read(self, n: int = 1) -> str:
        while True:
            b = os.read(self.fd, 1)
            if not b:
                return ''
            if c := self.dec.decode(b):
                return c


class EscReader:
    """A text stream whose lone Escape is told apart from a paste mark by looking one byte ahead."""

    def __init__(self, stream):
        self.s, self.ahead = stream, ''

    def read(self, n: int = 1) -> str:
        if self.ahead:
            c, self.ahead = self.ahead, ''
            return c
        return self.s.read(1)

    def peek_esc(self) -> bool:
        """A paste mark's '[' follows its Escape at once; a lone Escape (Stop) has nothing after it within 50 ms."""
        fd = getattr(self.s, 'fd', None)
        if fd is not None:
            import select
            if not select.select([fd], [], [], 0.05)[0]:
                return False
        self.ahead = self.s.read(1)
        return self.ahead == '['


def chat(a: dict, stdin=None) -> int:
    cwd, notes = os.getcwd(), Path(a['notes'])
    t = acp.Transcript(notes, a['sid'], cwd, a['model'])
    c = acp.Client(a['agent'] or acp.agent_argv(a['model']), cwd, a['fence'], t)
    now = Now(notes, a['sid'])
    state = {'agent_sid': '', 'busy': False}

    def stop():
        if state['busy'] and state['agent_sid']:
            c.send({'method': 'session/cancel', 'params': {'sessionId': state['agent_sid']}})
            t.note('stopped by the person')

    # read a byte at a time from its file descriptor: a buffered text read can wait for more than one key
    term = stdin or FdTerm(sys.stdin.fileno())
    inbox = Inbox(EscReader(term), stop)
    inbox.changed = lambda: state['busy'] and now.set('busy', [x for x in list(inbox.q.queue) if x is not None])
    try:
        state['agent_sid'] = acp.start(c, notes, a['sid'], cwd, a['resume'])
        pending: list[str] = []
        if not a['resume']:
            system = Path(a['system_file']).read_text(encoding='utf-8') if a['system_file'] and Path(a['system_file']).exists() else ''
            first = Path(a['prompt_file']).read_text(encoding='utf-8') if a['prompt_file'] and Path(a['prompt_file']).exists() else ''
            if first.strip():
                pending.append(system + chat_guide(a['sid'], a['runner']) + '\n\n---\n\n' + first)
            else:
                c.t.note('chat started')
                pending_system = system + chat_guide(a['sid'], a['runner'])
                state['system'] = pending_system
        ending = False
        while not ending:
            if not pending:
                now.set('idle', [])
                got = inbox.q.get()
                if got is None:
                    return 0
                pending = [got]
            more = inbox.take()
            ending = None in more
            pending += [x for x in more if x is not None]
            text = '\n\n'.join(pending)
            pending = []
            if text.strip() in ('/exit', '/quit'):
                return 0
            if state.get('system'):
                text, state['system'] = state['system'] + '\n\n---\n\n' + text, ''
            now.set('busy', [])
            state['busy'] = True
            try:
                turn(c, state['agent_sid'], text, images_in(text, cwd))
            finally:
                state['busy'] = False
        return 0
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        t.note(str(e))
        return 1
    finally:
        now.gone()
        c.close()


def turn(c: acp.Client, agent_sid: str, text: str, images: list[dict]) -> str:
    """One chat turn: the stop reason ('cancelled' after a Stop)."""
    c.t.user(text)
    r = c.call('session/prompt', {'sessionId': agent_sid, 'prompt': [{'type': 'text', 'text': text}, *images]})
    c.end_message(usage=r.get('usage') or c.usage or None)
    c.usage, c.denied = {}, []
    stop = str(r.get('stopReason') or '')
    if stop == 'cancelled':
        c.t.write('user', {'role': 'user', 'content': [{'type': 'text', 'text': '[Request interrupted by user]'}]})
    print(flush=True)
    return stop


def parse(argv: list[str]) -> dict:
    a = acp.parse([x for x in argv if x != '--chat'])
    a['runner'] = ''
    if '--runner' in argv:
        a['runner'] = argv[argv.index('--runner') + 1]
    return a


def argv(n: int, sid: str, resume: bool, ask: str = '') -> list[str]:
    """Control session `n` as this chat client; `ask` is its first message (control_harness.argv's ACP twin)."""
    from agent_runner import control as K, state, slots
    from agent_runner.chat_commands import brief as commands_brief
    from agent_runner.config import shown_cmd
    from agent_runner.fallback import note_model
    C, model = state.C, K.control_model()
    note_model(sid, model)
    C.notes(f'{sid}.brief').write_text(K.control_brief(harness=True) + commands_brief(K.control_cmd(), state.ROOT),
                                       encoding='utf-8')
    pf = C.notes(f'control{n}.prompt')
    pf.write_text(ask, encoding='utf-8')
    if not resume:
        (C.notes('harness-sessions') / f'{sid}.jsonl').parent.mkdir(parents=True, exist_ok=True)
        (C.notes('harness-sessions') / f'{sid}.jsonl').touch()
    fence = [*slots.fence_argv(), 'control']
    return [sys.executable, str(Path(__file__).resolve()), '--chat',
            '--resume' if resume else '--session-id', sid, '--model', model, '--notes', str(C.notes()),
            '--fence-cmd', json.dumps(fence), '--system-file', str(C.notes(f'{sid}.brief')),
            '--prompt-file', str(pf), '--runner', shown_cmd()]


def main(argv_: list[str] | None = None, stdin=None) -> int:
    return chat(parse(sys.argv[1:] if argv_ is None else argv_), stdin)


if __name__ == '__main__':
    sys.exit(main())
