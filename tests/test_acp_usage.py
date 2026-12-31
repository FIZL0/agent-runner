"""F890b: a quota error over ACP is held or falls back ([models] fallback) and never hangs; a silent agent ends the
session; Copilot, Codex and Antigravity usage read as the run page's usage rows."""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from _check import check as _ok, report


def check(what, ok, extra=''):
    _ok(bool(ok), what, extra)


from agent_runner import acp, acp_usage, fallback as FB, state  # noqa: E402

FAKE = r'''
import json, sys, os, time
mode = os.environ['FAKE_MODE']
def send(m): sys.stdout.write(json.dumps({'jsonrpc': '2.0', **m}) + '\n'); sys.stdout.flush()
for line in sys.stdin:
    m = json.loads(line)
    meth = m.get('method')
    if meth == 'initialize':
        send({'id': m['id'], 'result': {'protocolVersion': 1, 'agentCapabilities': {}, 'authMethods': []}})
    elif meth == 'session/new':
        send({'id': m['id'], 'result': {'sessionId': 'a1'}})
    elif meth == 'session/prompt':
        if mode == 'quota':
            send({'id': m['id'], 'error': {'code': 429, 'message': 'You have exceeded your premium request quota. resets 3pm'}})
        else:
            time.sleep(60)
'''


def run_fake(tmp: Path, mode: str, sid: str) -> tuple[int, float]:
    fake = tmp / 'fake.py'
    fake.write_text(FAKE)
    (tmp / 'brief.md').write_text('BRIEF')
    os.environ['FAKE_MODE'] = mode
    os.environ.pop('AGENT_RUNNER_SLOT', None)
    t0 = time.time()
    code = acp.main(['--session-id', sid, '--model', 'copilot:gpt-x', '--notes', str(tmp / 'notes'),
                     '--agent-cmd', json.dumps([sys.executable, str(fake)]), '--prompt-file', str(tmp / 'brief.md'),
                     '--idle', '5', '--quiet', '2'], stdin=io.StringIO(''))
    return code, time.time() - t0


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix='acp-usage-'))
    notes = tmp / 'notes'
    notes.mkdir()
    cwd = os.getcwd()
    os.chdir(tmp)
    try:
        code, took = run_fake(tmp, 'quota', 's-quota')
        check('quota error ends the session at once', code == 1 and took < 30, (code, took))
        es = [json.loads(l) for l in (notes / 'harness-sessions' / 's-quota.jsonl').read_text().splitlines()]
        check('quota written as a usage-limit error', es[-1].get('isApiErrorMessage') and es[-1].get('error') == 'rate_limit', es[-1])
        code, took = run_fake(tmp, 'silent', 's-silent')
        check('a silent agent ends the session (never hangs)', code == 1 and took < 30, (code, took))
    finally:
        os.chdir(cwd)

    # the reap: the cap text is read, copilot marked capped, the fallback taken
    state.C = SimpleNamespace(notes=lambda n: notes / n, fallback=['copilot:gpt-x', 'opus'], command='run',
                              providers={}, models={'code': 'copilot:gpt-x'})
    with mock.patch('agent_runner.slots.transcript', lambda sid: str(notes / 'harness-sessions' / f'{sid}.jsonl')), \
            mock.patch('agent_runner.slots.backend', lambda: SimpleNamespace(entry=lambda d: d)), \
            mock.patch('agent_runner.fallback.session_model', lambda sid: 'copilot:gpt-x'), \
            mock.patch('agent_runner.fallback.harness_model', lambda m, p: ':' in m), \
            mock.patch('agent_runner.login.missing', lambda m, c: ''), \
            mock.patch('agent_runner.claude_use.lacking', lambda m, c: False), \
            mock.patch('agent_runner.fallback.log', lambda *a, **k: None):
        text = FB.cap_text('s-quota')
        check('cap text read from the ACP transcript', 'quota' in text, text)
        got = FB.fallback_due('T1', 's-quota')
        check('fallback taken: opus', got and got[0] == 'opus', got)
        check('copilot held (capped)', FB.is_capped('copilot'), FB.capped_now())
        state.C.fallback = []
        (notes / 'capped.json').unlink(missing_ok=True)
        check('no chain: no fallback, it waits for the reset', FB.fallback_due('T2', 's-quota') is None)

    # usage rows
    d = {'quota_reset_date': '2027-01-01', 'quota_snapshots': {'premium_interactions': {
        'percent_remaining': 18.1, 'remaining': 23355, 'entitlement': 129000, 'unlimited': False}}}
    r = acp_usage.copilot_rows(d)
    check('copilot premium used %', r and r[0]['name'] == 'Copilot' and r[0]['pct'] == 82, r)
    check('unlimited copilot: no row', not acp_usage.copilot_rows({'quota_snapshots': {'premium_interactions': {'unlimited': True}}}))
    home = tmp / 'home'
    s = home / '.codex' / 'sessions' / '2026'
    s.mkdir(parents=True)
    (s / 'rollout-1.jsonl').write_text(json.dumps({'type': 'event_msg', 'payload': {'type': 'token_count', 'rate_limits': {
        'primary': {'used_percent': 40.4, 'window_minutes': 300}, 'secondary': {'used_percent': 9}}}}) + '\n')
    check('codex rate limits', [x['pct'] for x in acp_usage.codex_usage(home)] == [40, 9])
    (home / '.copilot').mkdir()
    (home / '.copilot' / 'config.json').write_text('// c\n{"host": "https://example.ghe.com", "x": 1}')
    check('copilot host from its config', acp_usage.copilot_host(home) == 'example.ghe.com')
    (tmp / 'u').mkdir()
    rows = acp_usage.rows(tmp / 'u', reader=lambda: r, wait=True)
    check('rows for the run page', rows == [{'name': 'Copilot', 'pct': 82}], rows)
    check('cached rows', acp_usage.rows(tmp / 'u', reader=lambda: []) == rows)
    check('settings name copilot', acp_usage.used_providers(SimpleNamespace(models={'provider': 'copilot'}, fallback=[])) == {'copilot'})


if __name__ == '__main__':
    raise SystemExit(report([main]))
