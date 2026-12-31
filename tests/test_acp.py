"""F890a: ACP sessions (agent_runner/acp.py) against a fake ACP agent: the brief as first prompt, a tell as the
next, the git fence answering a permission request (git push denied), resume by session/load, the Claude-shaped
transcript, and API-key sign-in refused."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from _check import RUN, check as _check_ok, report


def check(what, ok, extra=''):
    _check_ok(bool(ok), what, extra)


from agent_runner import acp

FAKE = r'''
import json, sys, os
log = open(os.environ['FAKE_LOG'], 'a')
def send(m): sys.stdout.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n'); sys.stdout.flush()
pending = {}
nid = [100]
def ask_permission(sid, cmd):
    nid[0] += 1
    send({'id': nid[0], 'method': 'session/request_permission', 'params': {'sessionId': sid,
          'toolCall': {'toolCallId': 'tc1', 'title': cmd, 'kind': 'execute', 'rawInput': {'command': cmd}},
          'options': [{'optionId': 'yes', 'name': 'Allow', 'kind': 'allow_once'},
                      {'optionId': 'always', 'name': 'Always', 'kind': 'allow_always'},
                      {'optionId': 'no', 'name': 'Reject', 'kind': 'reject_once'}]}})
    while True:
        m = json.loads(sys.stdin.readline())
        if m.get('id') == nid[0] and 'result' in m:
            return m['result']['outcome'].get('optionId')
for line in sys.stdin:
    m = json.loads(line)
    log.write(json.dumps({'method': m.get('method'), 'params': m.get('params')}) + '\n'); log.flush()
    meth, p = m.get('method'), m.get('params') or {}
    if meth == 'initialize':
        send({'id': m['id'], 'result': {'protocolVersion': 1, 'agentCapabilities': {'loadSession': True},
              'authMethods': [{'id': 'copilot-login', 'name': 'Log in with Copilot CLI'},
                              {'id': 'api-key', 'name': 'Use an API key'}]}})
    elif meth == 'session/new':
        send({'id': m['id'], 'result': {'sessionId': 'agent-s1'}})
    elif meth == 'session/load':
        send({'method': 'session/update', 'params': {'sessionId': p['sessionId'], 'update': {
              'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'OLD REPLAY'}}}})
        send({'id': m['id'], 'result': {}})
    elif meth == 'session/prompt':
        text = p['prompt'][0]['text']
        sid = p['sessionId']
        if 'PUSH' in text:
            for cmd in ('git push origin main', 'git status'):
                got = ask_permission(sid, cmd)
                log.write(json.dumps({'permission': cmd, 'answer': got}) + '\n'); log.flush()
            send({'method': 'session/update', 'params': {'sessionId': sid, 'update': {'sessionUpdate': 'tool_call',
                  'toolCallId': 'tc1', 'title': 'git status', 'kind': 'execute', 'rawInput': {'command': 'git status'}}}})
            send({'method': 'session/update', 'params': {'sessionId': sid, 'update': {'sessionUpdate': 'tool_call_update',
                  'toolCallId': 'tc1', 'status': 'completed', 'content': [{'type': 'content', 'content': {'type': 'text', 'text': 'clean'}}]}}})
        send({'method': 'session/update', 'params': {'sessionId': sid, 'update': {
              'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'got: ' + text[:20]}}}})
        send({'id': m['id'], 'result': {'stopReason': 'end_turn', 'usage': {'inputTokens': 11, 'outputTokens': 7}}})
'''


def entries(f: Path) -> list[dict]:
    return [json.loads(x) for x in f.read_text().splitlines()]


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix='acp-test-'))
    repo, notes, wt = tmp / 'repo', tmp / 'notes', tmp / 'slots' / 's1'
    for d in (repo, notes, wt):
        d.mkdir(parents=True)
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    subprocess.run(['git', 'init', '-q', str(wt)], check=True)
    fake = tmp / 'fake_agent.py'
    fake.write_text(FAKE)
    log = tmp / 'agent.log'
    os.environ['FAKE_LOG'] = str(log)
    os.environ['AGENT_RUNNER'] = '1'
    os.environ.pop('AGENT_RUNNER_SLOT', None)
    fence = [sys.executable, str(RUN), 'fence', str(repo), str(tmp / 'slots'), str(notes), '0']
    (tmp / 'brief.md').write_text('BRIEF: do the task')
    (tmp / 'rules.md').write_text('RULES first')
    base = ['--model', 'copilot:gpt-x', '--notes', str(notes), '--fence-cmd', json.dumps(fence),
            '--agent-cmd', json.dumps([sys.executable, str(fake)]), '--idle', '20']

    # pure parts
    check('api-key method spotted', acp.api_key_method({'id': 'api-key', 'name': 'Use an API key'}))
    check('plan login kept', not acp.api_key_method({'id': 'copilot-login', 'name': 'Log in with Copilot CLI'}))
    check('no *_API_KEY in the agent env', acp.agent_env({'OPENAI_API_KEY': 'x', 'PATH': '/b'}) == {'PATH': '/b'})
    check('reject picks reject_once', acp.pick_option([{'optionId': 'a', 'kind': 'allow_always'},
                                                       {'optionId': 'r', 'kind': 'reject_once'}], False) == 'r')
    check('on_acp needs [run] acp', not acp.on_acp('copilot:x', {'acp': False}) and acp.on_acp('copilot:x', {'acp': True})
          and acp.on_acp('codex:x', {'acp': True}) and not acp.on_acp('gemini:x', {'acp': True}))

    # a new session: brief, then a tell with a git push in it, then stdin closes
    cwd0 = os.getcwd()
    os.chdir(wt)
    try:
        tells = io.StringIO('please PUSH it\n')
        code = acp.main(['--session-id', 'sid1', *base, '--system-file', str(tmp / 'rules.md'),
                         '--prompt-file', str(tmp / 'brief.md')], stdin=_delayed(tells))
        check('session ends 0', code == 0, code)
        calls = entries(log)
        prompts = [c['params']['prompt'][0]['text'] for c in calls if c.get('method') == 'session/prompt']
        check('first prompt is rules + brief', prompts and prompts[0] == 'RULES first\n\nBRIEF: do the task', prompts)
        check('the tell is the next prompt', len(prompts) == 3 and prompts[1] == 'please PUSH it', prompts)
        check('the agent is told what the fence denied', len(prompts) == 3 and 'git fence denied' in prompts[2], prompts)
        answers = {c['permission']: c['answer'] for c in calls if 'permission' in c}
        check('git push denied by the fence', answers.get('git push origin main') == 'no', answers)
        check('git status allowed once', answers.get('git status') == 'yes', answers)
        check('no authenticate call (API key refused)', not any(c.get('method') == 'authenticate' for c in calls))
        tf = notes / 'harness-sessions' / 'sid1.jsonl'
        es = entries(tf)
        kinds = [e['type'] for e in es]
        check('transcript has user and assistant entries', 'user' in kinds and 'assistant' in kinds, kinds)
        a = [e for e in es if e['type'] == 'assistant']
        check('assistant text and usage in Claude shape', a[0]['message']['content'][0]['text'].startswith('got: RULES')
              and a[0]['message']['usage']['input_tokens'] == 11 and a[0]['sessionId'] == 'sid1', a[0])
        check('tool_use and tool_result written', any(b.get('type') == 'tool_use' for e in a for b in e['message']['content'])
              and any(isinstance(e['message'].get('content'), list) and e['message']['content'][0].get('type') == 'tool_result'
                      for e in es if e['type'] == 'user'))
        check('fence denial noted', any(e['type'] == 'system' and 'denied' in e['message']['content'] for e in es))
        check('agent session id saved', json.loads((notes / 'acp-sessions' / 'sid1.json').read_text())['agentSessionId'] == 'agent-s1')

        # resume after a drop: session/load with the saved id, replay not written, a go-on prompt
        n = len(es)
        log.write_text('')
        code = acp.main(['--resume', 'sid1', *base], stdin=io.StringIO(''))
        calls = entries(log)
        check('resume ends 0', code == 0, code)
        loads = [c['params'] for c in calls if c.get('method') == 'session/load']
        check('resume loads the saved session', loads and loads[0]['sessionId'] == 'agent-s1', calls)
        check('resume sends no session/new', not any(c.get('method') == 'session/new' for c in calls))
        es = entries(tf)
        check('replay not written again', len(es) > n and not any('OLD REPLAY' in json.dumps(e) for e in es))
        check('resume of an unknown session fails', acp.main(['--resume', 'nope', *base], stdin=io.StringIO('')) == 1)
    finally:
        os.chdir(cwd0)

    # the slots backend: routed only behind [run] acp
    from agent_runner import slots
    b = acp.backend()
    argv = b.argv('', Path('/p'), 'sid', ['--session-id', 'sid'])
    check('backend runs acp.py', argv[1].endswith('acp.py') and argv[-1] == '/p', argv)


def _delayed(s: io.StringIO):
    """A stdin whose lines come after the first turn has started (as a tell typed later)."""
    class D:
        def __iter__(self):
            time.sleep(0.5)
            yield from s
    return D()


if __name__ == '__main__':
    raise SystemExit(report([main]))
