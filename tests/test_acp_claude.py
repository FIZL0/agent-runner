"""F890h: Claude over ACP (agent_runner/acp_claude.py) against a fake `claude-agent-acp`: routing behind
[run] acp_claude, the plan login only (no login stops the session before the agent starts; ANTHROPIC_API_KEY and
the auth token never reach it; API-key auth methods refused), the model as ANTHROPIC_MODEL, a git push denied,
the brief prompted, the agent's session id saved."""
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


from agent_runner import acp, acp_claude

FAKE = r'''
import json, sys, os
log = open(os.environ['FAKE_LOG'], 'a')
log.write(json.dumps({'argv': sys.argv[1:], 'model': os.environ.get('ANTHROPIC_MODEL'),
          'keys': sorted(k for k in os.environ if k.startswith('ANTHROPIC_') and k != 'ANTHROPIC_MODEL')}) + '\n')
def send(m): sys.stdout.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n'); sys.stdout.flush()
pending = {}
for line in sys.stdin:
    m = json.loads(line)
    log.write(json.dumps({'method': m.get('method'), 'result': m.get('result')}) + '\n'); log.flush()
    meth, p = m.get('method'), m.get('params') or {}
    if meth == 'initialize':
        send({'id': m['id'], 'result': {'protocolVersion': 1, 'agentCapabilities': {'loadSession': True,
              'promptCapabilities': {'image': True}},
              'authMethods': [{'id': 'claude-login', 'name': 'Log in with Claude'},
                              {'id': 'anthropic-api-key', 'name': 'Use Anthropic API key'}]}})
    elif meth == 'session/new':
        send({'id': m['id'], 'result': {'sessionId': 'cl-s1'}})
    elif meth == 'session/set_mode':
        send({'id': m['id'], 'result': {}})
    elif meth == 'session/prompt':
        sid = p['sessionId']
        pending['prompt'] = m['id']
        send({'id': 900, 'method': 'session/request_permission', 'params': {'sessionId': sid,
              'toolCall': {'toolCallId': 't1', 'kind': 'execute', 'rawInput': {'command': 'git push origin main'}},
              'options': [{'optionId': 'allow', 'kind': 'allow_once', 'name': 'Allow'},
                          {'optionId': 'reject', 'kind': 'reject_once', 'name': 'Reject'}]}})
    elif m.get('id') == 900 and 'result' in m:
        sid = 'cl-s1'
        send({'method': 'session/update', 'params': {'sessionId': sid, 'update': {
              'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'done'}}}})
        send({'id': pending['prompt'], 'result': {'stopReason': 'end_turn'}})
'''


FENCE = ('import json,sys; c=json.load(sys.stdin)["tool_input"].get("command",""); '
         'print(json.dumps({"hookSpecificOutput": {"permissionDecision": "deny" if "push" in c else "allow"}}))')


def lines(f: Path) -> list[dict]:
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix='acp-claude-test-'))
    notes, wt, bindir, cfg = tmp / 'notes', tmp / 'wt', tmp / 'bin', tmp / 'claude'
    for d in (notes, wt, bindir, cfg):
        d.mkdir(parents=True)
    fake = tmp / 'fake.py'
    fake.write_text(FAKE)
    log = tmp / 'agent.log'
    os.environ.update(FAKE_LOG=str(log), ANTHROPIC_API_KEY='k', ANTHROPIC_AUTH_TOKEN='t',
                      CLAUDE_CODE_USE_BEDROCK='1', CLAUDE_CONFIG_DIR=str(cfg))
    agent = bindir / 'claude-agent-acp'
    agent.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n')
    agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
    path0 = os.environ['PATH']

    check('claude models', acp_claude.is_claude('opus') and acp_claude.is_claude('claude:opus')
          and not acp_claude.is_claude('codex:gpt-5') and not acp_claude.is_claude(''))
    check('[run] acp_claude routes claude through ACP', acp.on_acp('opus', {'acp_claude': True})
          and not acp.on_acp('opus', {'acp': True}) and not acp.on_acp('opus', {}))
    check('acp_claude leaves other providers alone', not acp.on_acp('codex:x', {'acp_claude': True}))
    check('API-key auth method refused', [m['id'] for m in acp.plan_methods(
        [{'id': 'claude-login', 'name': 'Log in with Claude'},
         {'id': 'anthropic-api-key', 'name': 'Use Anthropic API key'}])] == ['claude-login'])
    e = acp_claude.env('claude:opus', {'ANTHROPIC_API_KEY': 'k', 'ANTHROPIC_AUTH_TOKEN': 't', 'HOME': '/h'})
    check('env: no key or token, model set', e == {'HOME': '/h', 'ANTHROPIC_MODEL': 'opus'}, e)

    base = ['--model', 'opus', '--notes', str(notes), '--once', '--fence-cmd', json.dumps([sys.executable, '-c', FENCE]),
            '--session-id']
    (tmp / 'brief.md').write_text('BRIEF')
    cwd0 = os.getcwd()
    os.chdir(wt)
    try:
        os.environ['PATH'] = f'{bindir}{os.pathsep}{path0}'
        check('agent is claude-agent-acp', acp.agent_argv('opus') == [str(agent)], acp.agent_argv('opus'))

        code = acp.main([*base, 'sid0', '--prompt-file', str(tmp / 'brief.md')], stdin=io.StringIO(''))
        check('not signed in: the session stops before the agent starts', code == 1 and lines(log) == [], code)

        acp_claude.credentials().write_text('{}')
        code = acp.main([*base, 'sid1', '--prompt-file', str(tmp / 'brief.md')], stdin=io.StringIO(''))
        calls = lines(log)
        check('session ends 0', code == 0, code)
        check('model passed as ANTHROPIC_MODEL', calls and calls[0].get('model') == 'opus', calls[:1])
        check('no API key, token or Bedrock switch in the agent env', calls and calls[0]['keys'] == [], calls[:1])
        check('permission mode set to default', any(c.get('method') == 'session/set_mode' for c in calls))
        check('no authenticate call', not any(c.get('method') == 'authenticate' for c in calls))
        answers = [c['result'] for c in calls if c.get('result')]
        check('git push denied by the fence', answers and 'reject' in json.dumps(answers[0]), answers)
        saved = json.loads(acp.session_file(notes, 'sid1').read_text())
        check('agent session id saved for resume', saved.get('agentSessionId') == 'cl-s1', saved)
        tr = notes / 'harness-sessions' / 'sid1.jsonl'
        check('transcript written', tr.exists() and 'done' in tr.read_text())
    finally:
        os.chdir(cwd0)
        os.environ['PATH'] = path0


if __name__ == '__main__':
    raise SystemExit(report([main]))
