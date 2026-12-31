"""F890d: Codex over ACP (agent_runner/acp_codex.py) against a fake codex-acp: a ChatGPT login only (API-key auth
methods, an API-key auth.json and *_API_KEY variables refused), codex-acp found or installed on demand, the model
as `-c model=...`, and the run page's codex login running `codex login --device-auth`."""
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


from agent_runner import acp, acp_codex, provider_login

FAKE = r'''
import json, sys, os
log = open(os.environ['FAKE_LOG'], 'a')
log.write(json.dumps({'argv': sys.argv[1:], 'keys': sorted(k for k in os.environ if k.endswith('_API_KEY'))}) + '\n')
def send(m): sys.stdout.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n'); sys.stdout.flush()
for line in sys.stdin:
    m = json.loads(line)
    log.write(json.dumps({'method': m.get('method')}) + '\n'); log.flush()
    meth, p = m.get('method'), m.get('params') or {}
    if meth == 'initialize':
        send({'id': m['id'], 'result': {'protocolVersion': 1, 'agentCapabilities': {'loadSession': True},
              'authMethods': [{'id': 'chatgpt', 'name': 'Login with ChatGPT'},
                              {'id': 'codex-api-key', 'name': 'Use CODEX_API_KEY'},
                              {'id': 'openai-api-key', 'name': 'Use OPENAI_API_KEY'}]}})
    elif meth == 'session/new':
        send({'id': m['id'], 'result': {'sessionId': 'codex-s1'}})
    elif meth == 'session/prompt':
        sid = p['sessionId']
        send({'method': 'session/update', 'params': {'sessionId': sid, 'update': {
              'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'done'}}}})
        send({'id': m['id'], 'result': {'stopReason': 'end_turn'}})
'''


def lines(f: Path) -> list[dict]:
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix='acp-codex-test-'))
    home, notes, wt, bindir = tmp / 'codex', tmp / 'notes', tmp / 'wt', tmp / 'bin'
    for d in (home, notes, wt, bindir):
        d.mkdir(parents=True)
    os.environ['CODEX_HOME'] = str(home)
    os.environ['XDG_CACHE_HOME'] = str(tmp / 'cache')
    os.environ['CODEX_API_KEY'] = 'sk-test'
    os.environ['OPENAI_API_KEY'] = 'sk-test'
    fake = tmp / 'fake.py'
    fake.write_text(FAKE)
    log = tmp / 'agent.log'
    os.environ['FAKE_LOG'] = str(log)
    auth = home / 'auth.json'

    # the login: ChatGPT only
    check('no auth.json: not signed in', acp_codex.auth_mode() == '' and 'not signed in' in acp_codex.refusal())
    auth.write_text(json.dumps({'auth_mode': 'apikey', 'OPENAI_API_KEY': 'sk-x'}))
    check('API-key auth.json refused', acp_codex.auth_mode() == 'apikey' and 'API key' in acp_codex.refusal())
    auth.write_text(json.dumps({'OPENAI_API_KEY': None, 'tokens': {'id_token': 'x'}}))
    check('ChatGPT tokens accepted', acp_codex.auth_mode() == 'chatgpt' and acp_codex.refusal() == '')
    check('codex API-key methods refused', acp.api_key_method({'id': 'codex-api-key', 'name': 'Use CODEX_API_KEY'})
          and acp.api_key_method({'id': 'openai-api-key', 'name': 'Use OPENAI_API_KEY'})
          and not acp.api_key_method({'id': 'chatgpt', 'name': 'Login with ChatGPT'}))

    # the agent: on PATH, then installed on demand, the model as -c model=
    path0 = os.environ['PATH']
    os.environ['PATH'] = f'{bindir}{os.pathsep}/usr/bin{os.pathsep}/bin'  # no real codex-acp or npm here
    try:
        check('test PATH has no other codex-acp', not acp_codex.installed() or acp_codex.installed().startswith(str(tmp)))
        exe = bindir / 'codex-acp'
        exe.write_text('#!/bin/sh\n')
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
        got = acp_codex.argv('gpt-x')
        check('codex-acp on PATH, model as -c', got == [str(exe), '-c', 'model="gpt-x"'], got)
        check('acp.agent_argv routes codex here', acp.agent_argv('codex:gpt-x') == got)
        exe.unlink()
        npm = bindir / 'npm'  # a fake npm that "installs" into --prefix
        npm.write_text('#!/bin/sh\nmkdir -p "$3/node_modules/.bin"\nprintf "#!/bin/sh\\n" > "$3/node_modules/.bin/codex-acp"\n'
                       'chmod +x "$3/node_modules/.bin/codex-acp"\n')
        npm.chmod(npm.stat().st_mode | stat.S_IXUSR)
        got = acp_codex.argv('')
        want = tmp / 'cache' / 'agent-runner' / 'codex-acp' / 'node_modules' / '.bin' / 'codex-acp'
        check('installed on demand under the cache', got == [str(want)], got)
    finally:
        os.environ['PATH'] = path0

    # a session on the fake agent: no API key reaches it, no authenticate call, the prompt answered
    base = ['--model', 'codex:gpt-x', '--notes', str(notes), '--agent-cmd', json.dumps([sys.executable, str(fake)]),
            '--once', '--session-id']
    (tmp / 'brief.md').write_text('BRIEF')
    cwd0 = os.getcwd()
    os.chdir(wt)
    try:
        code = acp.main([*base, 'sid1', '--prompt-file', str(tmp / 'brief.md')], stdin=io.StringIO(''))
        calls = lines(log)
        check('session ends 0', code == 0, code)
        check('no *_API_KEY in the agent env', calls and calls[0]['keys'] == [], calls[:1])
        check('no authenticate call', not any(c.get('method') == 'authenticate' for c in calls))
        check('the brief was prompted', any(c.get('method') == 'session/prompt' for c in calls))
        auth.write_text(json.dumps({'auth_mode': 'apikey'}))
        log.write_text('')
        code = acp.main([*base, 'sid2', '--prompt-file', str(tmp / 'brief.md')], stdin=io.StringIO(''))
        check('an API-key login stops the session before the agent starts a session', code == 1
              and not any(c.get('method') == 'session/new' for c in lines(log)), code)
    finally:
        os.chdir(cwd0)

    # the run page's login sheet: codex's own ChatGPT login while ACP is on
    on0 = provider_login.acp_on
    try:
        provider_login.acp_on = lambda: True
        got = provider_login.argv('login-codex', {})
        check('login sheet runs codex login --device-auth', got[-2:] == ['login', '--device-auth'], got)
        provider_login.acp_on = lambda: False
        got = provider_login.argv('login-codex', {})
        check('ACP off: the runner\'s own login', got[-2:] == ['login', 'codex'], got)
    finally:
        provider_login.acp_on = on0


if __name__ == '__main__':
    raise SystemExit(report([main]))
