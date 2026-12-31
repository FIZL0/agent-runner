"""F890f: ollama and [models.providers] over ACP on `opencode acp` (agent_runner/acp_opencode.py) against a fake
agent: routing, the one-provider OpenCode config, no OpenCode login or *_API_KEY reaching it, an own provider's key
by reference only, opencode found or installed on demand."""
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


from agent_runner import acp, acp_opencode

FAKE = r'''
import json, sys, os
log = open(os.environ['FAKE_LOG'], 'a')
log.write(json.dumps({'argv': sys.argv[1:], 'keys': sorted(k for k in os.environ if k.endswith('_API_KEY')),
                      'config': os.environ.get('OPENCODE_CONFIG_CONTENT'), 'data': os.environ.get('XDG_DATA_HOME'),
                      'key': os.environ.get('AGENT_RUNNER_PROVIDER_KEY'),
                      'cfgdir': os.environ.get('XDG_CONFIG_HOME'),
                      'opencode_config': os.environ.get('OPENCODE_CONFIG')}) + '\n')
def send(m): sys.stdout.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n'); sys.stdout.flush()
for line in sys.stdin:
    m = json.loads(line)
    log.write(json.dumps({'method': m.get('method')}) + '\n'); log.flush()
    meth, p = m.get('method'), m.get('params') or {}
    if meth == 'initialize':
        send({'id': m['id'], 'result': {'protocolVersion': 1, 'agentCapabilities': {'loadSession': True},
              'authMethods': [{'id': 'opencode-login', 'name': 'Login with opencode'}]}})
    elif meth == 'session/new':
        send({'id': m['id'], 'result': {'sessionId': 'oc-s1'}})
    elif meth == 'session/prompt':
        sid = p['sessionId']
        send({'method': 'session/update', 'params': {'sessionId': sid, 'update': {
              'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'done'}}}})
        send({'id': m['id'], 'result': {'stopReason': 'end_turn'}})
'''

MINE = {'mine': {'kind': 'openai', 'url': 'https://llm.example/v1', 'key_env': 'MINE_API_KEY', 'local': False}}


def lines(f: Path) -> list[dict]:
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix='acp-opencode-test-'))
    notes, wt, bindir = tmp / 'notes', tmp / 'wt', tmp / 'bin'
    for d in (notes, wt, bindir):
        d.mkdir(parents=True)
    os.environ['XDG_CACHE_HOME'] = str(tmp / 'cache')
    os.environ['ANTHROPIC_API_KEY'] = 'sk-ant'
    os.environ['MINE_API_KEY'] = 'sk-mine'
    os.environ['OPENCODE_CONFIG'] = '/somewhere/opencode.json'
    os.environ.pop('OLLAMA_HOST', None)
    fake = tmp / 'fake.py'
    fake.write_text(FAKE)
    log = tmp / 'agent.log'
    os.environ['FAKE_LOG'] = str(log)

    # routing: ollama and own providers, only with [run] acp; never claude
    check('ollama routes through ACP', acp.on_acp('ollama:qwen3', {'acp': True}) and not acp.on_acp('ollama:q', {}))
    check('own provider routes through ACP', acp.on_acp('mine:m', {'acp': True}, MINE)
          and not acp.on_acp('mine:m', {'acp': True}))
    check('claude does not', not acp.on_acp('claude:x', {'acp': True}, MINE) and not acp_opencode.serves('claude'))

    # the config: one provider alone, its model
    cfg = acp_opencode.config('ollama', 'qwen3', None, {})
    check('ollama at localhost:11434', cfg['provider']['ollama']['options']['baseURL'] == 'http://127.0.0.1:11434/v1', cfg)
    check('only that provider enabled, its model', cfg['enabled_providers'] == ['ollama'] and cfg['model'] == 'ollama/qwen3')
    check('OLLAMA_HOST followed', acp_opencode.ollama_url({'OLLAMA_HOST': '10.0.0.2:1234'}) == 'http://10.0.0.2:1234/v1')
    cfg = acp_opencode.config('mine', 'm', MINE, {})
    opts = cfg['provider']['mine']['options']
    check('own provider url and key by reference', opts == {'baseURL': 'https://llm.example/v1',
                                                             'apiKey': '{env:AGENT_RUNNER_PROVIDER_KEY}'}, opts)
    check('missing key refused', 'MINE_API_KEY' in acp_opencode.refusal('mine', MINE, {}))

    # the agent: on PATH, then installed on demand
    path0 = os.environ['PATH']
    os.environ['PATH'] = f'{bindir}{os.pathsep}/usr/bin{os.pathsep}/bin'
    try:
        if not acp_opencode.installed().startswith(str(tmp)) and acp_opencode.installed():
            check('test PATH has no other opencode', False, acp_opencode.installed())
        exe = bindir / 'opencode'
        exe.write_text('#!/bin/sh\n')
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
        check('opencode on PATH, as `opencode acp`', acp_opencode.argv() == [str(exe), 'acp'])
        exe.unlink()
        npm = bindir / 'npm'
        npm.write_text('#!/bin/sh\nmkdir -p "$3/node_modules/.bin"\nprintf "#!/bin/sh\\n" > "$3/node_modules/.bin/opencode"\n'
                       'chmod +x "$3/node_modules/.bin/opencode"\n')
        npm.chmod(npm.stat().st_mode | stat.S_IXUSR)
        want = tmp / 'cache' / 'agent-runner' / 'opencode' / 'node_modules' / '.bin' / 'opencode'
        check('installed on demand under the cache', acp_opencode.argv() == [str(want), 'acp'])
    finally:
        os.environ['PATH'] = path0

    # sessions on the fake agent
    (tmp / 'brief.md').write_text('BRIEF')
    cwd0 = os.getcwd()
    os.chdir(wt)
    try:
        for model, prov in (('ollama:qwen3', None), ('mine:m', MINE)):
            log.write_text('')
            args = ['--model', model, '--notes', str(notes), '--agent-cmd', json.dumps([sys.executable, str(fake)]),
                    '--once', '--session-id', 's-' + model.partition(':')[0], '--prompt-file', str(tmp / 'brief.md')]
            if prov:
                args += ['--providers', json.dumps(prov)]
            code = acp.main(args, stdin=io.StringIO(''))
            calls = lines(log)
            first = calls[0] if calls else {}
            check(f'{model}: session ends 0', code == 0, code)
            check(f'{model}: no *_API_KEY reaches opencode', first.get('keys') == [], first.get('keys'))
            check(f'{model}: no OpenCode config or login of the person', first.get('opencode_config') is None
                  and str(first.get('data', '')).startswith(str(tmp / 'cache'))
                  and str(first.get('cfgdir', '')).startswith(str(tmp / 'cache')), first)
            got = json.loads(first.get('config') or '{}')
            check(f'{model}: the one provider and model', got.get('model') == model.replace(':', '/'), got)
            check(f'{model}: own key only for own provider', first.get('key') == ('sk-mine' if prov else None))
            check(f'{model}: no authenticate, brief prompted', not any(c.get('method') == 'authenticate' for c in calls)
                  and any(c.get('method') == 'session/prompt' for c in calls))
    finally:
        os.chdir(cwd0)


if __name__ == '__main__':
    raise SystemExit(report([main]))
