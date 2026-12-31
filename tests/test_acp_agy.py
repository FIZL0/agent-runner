"""F890e: Antigravity over ACP (agent_runner/acp_agy.py) against a fake `agy acp`: the Google login only (no agy or
no login stops the session before the agent starts; API-key and Vertex variables never reach it; API-key and
Vertex auth methods refused), the model as `--model <id>`, the brief prompted, the agent's session id saved."""
from __future__ import annotations

import io
import json
import os
import stat
import sys
import tempfile
from pathlib import Path

from _check import check as _check_ok, report


def check(what, ok, extra=''):
    _check_ok(bool(ok), what, extra)


from agent_runner import acp, acp_agy, slots

FAKE = r'''
import json, sys, os
log = open(os.environ['FAKE_LOG'], 'a')
log.write(json.dumps({'argv': sys.argv[1:], 'keys': sorted(k for k in os.environ
          if k.endswith('_API_KEY') or k.startswith('GOOGLE_'))}) + '\n')
def send(m): sys.stdout.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n'); sys.stdout.flush()
for line in sys.stdin:
    m = json.loads(line)
    log.write(json.dumps({'method': m.get('method')}) + '\n'); log.flush()
    meth, p = m.get('method'), m.get('params') or {}
    if meth == 'initialize':
        send({'id': m['id'], 'result': {'protocolVersion': 1, 'agentCapabilities': {'loadSession': True},
              'authMethods': [{'id': 'oauth-personal', 'name': 'Log in with Google'},
                              {'id': 'gemini-api-key', 'name': 'Use Gemini API key'},
                              {'id': 'vertex-ai', 'name': 'Vertex AI'}]}})
    elif meth == 'session/new':
        send({'id': m['id'], 'result': {'sessionId': 'agy-s1'}})
    elif meth == 'session/prompt':
        sid = p['sessionId']
        send({'method': 'session/update', 'params': {'sessionId': sid, 'update': {
              'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'done'}}}})
        send({'id': m['id'], 'result': {'stopReason': 'end_turn'}})
'''


def lines(f: Path) -> list[dict]:
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix='acp-agy-test-'))
    notes, wt, bindir = tmp / 'notes', tmp / 'wt', tmp / 'bin'
    for d in (notes, wt, bindir):
        d.mkdir(parents=True)
    fake = tmp / 'fake.py'
    fake.write_text(FAKE)
    log = tmp / 'agent.log'
    signed = tmp / 'signed-in'
    os.environ.update(FAKE_LOG=str(log), GEMINI_API_KEY='k', GOOGLE_API_KEY='k', GOOGLE_GENAI_USE_VERTEXAI='true',
                      GOOGLE_APPLICATION_CREDENTIALS='/x.json')
    # a fake agy: `agy login --status` exits 0 while the signed-in file exists; `agy acp` runs the fake agent
    agy = bindir / 'agy'
    agy.write_text(f'#!/bin/sh\nif [ "$1" = login ]; then [ -e "{signed}" ]; exit $?; fi\n'
                   f'exec "{sys.executable}" "{fake}" "$@"\n')
    agy.chmod(agy.stat().st_mode | stat.S_IXUSR)
    path0 = os.environ['PATH']

    check('auth methods: Google kept, API key and Vertex refused',
          [m['id'] for m in acp_agy.google_methods([{'id': 'oauth-personal', 'name': 'Log in with Google'},
                                                    {'id': 'gemini-api-key', 'name': 'Use Gemini API key'},
                                                    {'id': 'vertex-ai', 'name': 'Vertex AI'}])] == ['oauth-personal'])
    check('[run] acp routes antigravity through ACP', acp.on_acp('antigravity:gemini-x', {'acp': True})
          and not acp.on_acp('antigravity:gemini-x', {}))

    base = ['--model', 'antigravity:sonnet', '--notes', str(notes), '--once', '--session-id']
    (tmp / 'brief.md').write_text('BRIEF')
    cwd0 = os.getcwd()
    os.chdir(wt)
    try:
        os.environ['PATH'] = f'{tmp / "none"}{os.pathsep}/usr/bin{os.pathsep}/bin'
        if not acp_agy.antigravity.exe():  # (an agy in /usr/bin would be the real one: skip there)
            check('no agy: refused before start', 'not installed' in acp_agy.refusal())
        os.environ['PATH'] = f'{bindir}{os.pathsep}{path0}'
        got = acp.agent_argv('antigravity:sonnet')
        check('agy acp with the tier\'s model id', got == [str(agy), 'acp', '--model', 'gemini-4-neon-medium'], got)

        code = acp.main([*base, 'sid0', '--prompt-file', str(tmp / 'brief.md')], stdin=io.StringIO(''))
        check('not signed in: the session stops before the agent starts', code == 1 and lines(log) == [], code)

        signed.write_text('')
        code = acp.main([*base, 'sid1', '--prompt-file', str(tmp / 'brief.md')], stdin=io.StringIO(''))
        calls = lines(log)
        check('session ends 0', code == 0, code)
        check('agent started as agy acp --model', calls and calls[0]['argv'] == ['acp', '--model', 'gemini-4-neon-medium'],
              calls[:1])
        check('no API key or Vertex variable in the agent env', calls and calls[0]['keys'] == [], calls[:1])
        check('no authenticate call', not any(c.get('method') == 'authenticate' for c in calls))
        check('the brief was prompted', any(c.get('method') == 'session/prompt' for c in calls))
        saved = json.loads(acp.session_file(notes, 'sid1').read_text())
        check('agent session id saved for resume', saved.get('agentSessionId') == 'agy-s1', saved)
        tr = (notes / 'harness-sessions' / 'sid1.jsonl')
        check('transcript written', tr.exists() and 'done' in tr.read_text())
    finally:
        os.chdir(cwd0)
        os.environ['PATH'] = path0
    check('the slots backend is the ACP one', type(acp.backend()).__name__ == 'Acp' and slots is not None)


if __name__ == '__main__':
    raise SystemExit(report([main]))
