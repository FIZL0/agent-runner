"""F890c: a control chat over ACP (agent_runner/acp_control.py) against a fake ACP agent: many turns, a message
queued while a turn runs, Escape cancelling a turn, an image attached, the brief and page guide in the first turn,
the .now file, resume by session/load."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

from _check import check as _check_ok, report


def check(what, ok, extra=''):
    _check_ok(bool(ok), what, extra)


from agent_runner import acp_control

FAKE = r'''
import json, sys, os, threading, time
log = open(os.environ['FAKE_LOG'], 'a')
lock = threading.Lock()
def send(m):
    with lock:
        sys.stdout.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n'); sys.stdout.flush()
cancel = threading.Event()
def turn(m):
    p = m['params']; text = p['prompt'][0]['text']
    if 'SLOW' in text:
        cancel.wait(20)
        send({'id': m['id'], 'result': {'stopReason': 'cancelled'}}); cancel.clear(); return
    send({'method': 'session/update', 'params': {'sessionId': p['sessionId'], 'update': {
          'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'got: ' + text[-30:]}}}})
    send({'id': m['id'], 'result': {'stopReason': 'end_turn'}})
for line in sys.stdin:
    m = json.loads(line)
    log.write(json.dumps({'method': m.get('method'), 'params': m.get('params')}) + '\n'); log.flush()
    meth = m.get('method')
    if meth == 'initialize':
        send({'id': m['id'], 'result': {'protocolVersion': 1, 'agentCapabilities': {'loadSession': True,
              'promptCapabilities': {'image': True}}, 'authMethods': []}})
    elif meth == 'session/new':
        send({'id': m['id'], 'result': {'sessionId': 'agent-c1'}})
    elif meth == 'session/load':
        send({'id': m['id'], 'result': {}})
    elif meth == 'session/cancel':
        cancel.set()
    elif meth == 'session/prompt':
        threading.Thread(target=turn, args=(m,), daemon=True).start()
'''


class Pipe:
    """A pipe fed by the test, as the chat's terminal."""

    def __init__(self):
        r, self.w = os.pipe()
        self.term = acp_control.FdTerm(r)
        self.fd = r

    def read(self, n=1):
        return self.term.read(1)

    def type(self, s: str):
        os.write(self.w, s.encode())

    def close(self):
        os.close(self.w)


def log_of(f: Path) -> list[dict]:
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def prompts(f: Path) -> list[list]:
    return [e['params']['prompt'] for e in log_of(f) if e.get('method') == 'session/prompt']


def wait(cond, secs=15):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix='acp-control-test-'))
    notes, wt = tmp / 'notes', tmp / 'wt'
    notes.mkdir()
    wt.mkdir()
    fake, flog = tmp / 'fake.py', tmp / 'fake.log'
    fake.write_text(FAKE)
    os.environ['FAKE_LOG'] = str(flog)
    (tmp / 'brief.md').write_text('CONTROL BRIEF')
    (tmp / 'prompt.md').write_text('first ask')
    png = wt / 'shot.png'
    png.write_bytes(b'\x89PNG\r\n\x1a\n' + b'0' * 20)
    args = ['--chat', '--session-id', 'c-sid', '--model', 'copilot:gpt-5', '--notes', str(notes),
            '--agent-cmd', json.dumps([sys.executable, str(fake)]), '--system-file', str(tmp / 'brief.md'),
            '--prompt-file', str(tmp / 'prompt.md'), '--runner', 'RUNCMD']
    old = os.getcwd()
    os.chdir(wt)
    try:
        pipe = Pipe()
        got = {}
        th = threading.Thread(target=lambda: got.setdefault('rc', acp_control.main(args, pipe)), daemon=True)
        th.start()
        check('first turn has the brief, the page guide and the ask', wait(lambda: len(prompts(flog)) >= 1)
              and all(w in prompts(flog)[0][0]['text'] for w in ('CONTROL BRIEF', 'publish-page', 'first ask', 'RUNCMD',
              f"--id {acp_control.page_id('c-sid', 'page')}")))
        nowf = notes / 'c-sid.now'
        check('.now says idle after the turn', wait(lambda: nowf.exists() and json.loads(nowf.read_text())['status'] == 'idle'))
        pipe.type('\x1b[200~look at shot.png\x1b[201~\r')
        check('second turn: the pasted message', wait(lambda: len(prompts(flog)) >= 2)
              and prompts(flog)[1][0]['text'] == 'look at shot.png')
        check('the image named goes along as an image block', len(prompts(flog)[1]) == 2
              and prompts(flog)[1][1]['type'] == 'image' and prompts(flog)[1][1]['mimeType'] == 'image/png')
        wait(lambda: json.loads(nowf.read_text())['status'] == 'idle')
        pipe.type('SLOW one\r')
        check('a slow turn is under way', wait(lambda: len(prompts(flog)) >= 3)
              and wait(lambda: json.loads(nowf.read_text())['status'] == 'busy'))
        pipe.type('queued A\r')
        pipe.type('queued B\r')
        time.sleep(0.3)
        check('messages wait while a turn runs', len(prompts(flog)) == 3)
        check('.now counts the queued messages', json.loads(nowf.read_text())['queued'] == 2
              and json.loads(nowf.read_text())['answers'] is True)
        pipe.type('\x1b')
        check('Escape cancels the turn', wait(lambda: any(e.get('method') == 'session/cancel' for e in log_of(flog))))
        check('the queued messages go in as one next turn', wait(lambda: len(prompts(flog)) >= 4)
              and 'queued A' in prompts(flog)[3][0]['text'] and 'queued B' in prompts(flog)[3][0]['text'])
        tr = notes / 'harness-sessions' / 'c-sid.jsonl'
        check('the transcript marks the stop', wait(lambda: 'Request interrupted' in tr.read_text()))
        wait(lambda: json.loads(nowf.read_text())['status'] == 'idle')
        pipe.close()
        th.join(10)
        check('the chat ends when its terminal closes', got.get('rc') == 0 and not nowf.exists(), got)
        # resume: session/load, then waits for the person (no turn of its own)
        n0 = len(prompts(flog))
        pipe = Pipe()
        got = {}
        rargs = [a if a != '--session-id' else '--resume' for a in args]
        th = threading.Thread(target=lambda: got.setdefault('rc', acp_control.main(rargs, pipe)), daemon=True)
        th.start()
        check('resume loads the agent session', wait(lambda: any(e.get('method') == 'session/load'
              and e['params']['sessionId'] == 'agent-c1' for e in log_of(flog))))
        pipe.type('after resume\r')
        check('a resumed chat takes the next message', wait(lambda: len(prompts(flog)) == n0 + 1)
              and prompts(flog)[-1][0]['text'] == 'after resume')
        pipe.close()
        th.join(10)
    finally:
        os.chdir(old)
    check('page ids are stable per chat and name', acp_control.page_id('s', 'a') == acp_control.page_id('s', 'a')
          != acp_control.page_id('s', 'b'))


if __name__ == '__main__':
    raise SystemExit(report([main]))
