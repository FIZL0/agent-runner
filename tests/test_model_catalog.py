"""F882: live model lists per provider, the day cache, the fallback to TIERS, and the newest-of-family tier rule."""
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _check import check, eq, report  # noqa: E402

os.environ['XDG_CACHE_HOME'] = tempfile.mkdtemp()
from agent_runner import model_catalog as MC  # noqa: E402
from agent_runner import config as CF  # noqa: E402

seen = []


def getter(reply):
    def get(url, headers=None):
        seen.append((url, headers or {}))
        if isinstance(reply, Exception):
            raise reply
        return reply
    return get


creds = {'github-copilot': {'type': 'oauth', 'access': 'tok-c'}, 'openai-codex': {'access': 'tok-x', 'accountId': 'acc'}}
cred = lambda pid: creds.get(pid, {})  # noqa: E731

# copilot: OpenAI-style {data: [{id}]}, bearer from Pi's login
ids = MC.fetch('copilot', get=getter({'data': [{'id': 'claude-opus-5.5'}, {'id': 'claude-opus-6'}, {'id': 'gpt-7'}]}), cred=cred)
eq(ids, ['claude-opus-5.5', 'claude-opus-6', 'gpt-7'], 'copilot list')
check(seen[-1][1].get('Authorization') == 'Bearer tok-c', 'copilot sends its token')
# codex: {models: [{slug}]} or OpenAI {data}
eq(MC.fetch('codex', get=getter({'models': [{'slug': 'gpt-6.3-sol'}]}), cred=cred), ['gpt-6.3-sol'], 'codex list')
check(seen[-1][1].get('chatgpt-account-id') == 'acc', 'codex sends its account')
eq(MC.fetch('codex', get=getter({'data': [{'id': 'gpt-6.3-sol'}]}), cred=cred), ['gpt-6.3-sol'], 'codex OpenAI shape')
# gemini: models.list with the API key from env
eq(MC.fetch('gemini', get=getter({'models': [{'name': 'models/gemini-pro-latest'}]}), cred=cred, env={'GEMINI_API_KEY': 'k'}),
   ['gemini-pro-latest'], 'gemini list')
check(seen[-1][1].get('x-goog-api-key') == 'k', 'gemini sends its key')
eq(MC.fetch('gemini', get=getter({}), cred=cred, env={}), [], 'gemini with no key lists none')
MC.fetch('gemini', get=getter({'models': []}), cred=lambda pid: {'type': 'api_key', 'key': 'stored'} if pid == 'google' else {}, env={})
check(seen[-1][1].get('x-goog-api-key') == 'stored', 'gemini uses its stored login')
# ollama: /api/tags at OLLAMA_HOST
eq(MC.fetch('ollama', get=getter({'models': [{'name': 'qwen3:8b'}]}), env={'OLLAMA_HOST': 'box:11434'}), ['qwen3:8b'], 'ollama list')
eq(seen[-1][0], 'http://box:11434/api/tags', 'ollama url')
# antigravity: `agy models`
out = 'Fetching available models...\ngemini-4-neon-high\tGemini Neon (High)\ngemini-5-neon-medium\tGemini Neon (Medium)\n'
from agent_runner import antigravity  # noqa: E402
antigravity.exe = lambda: '/usr/bin/agy'
eq(MC.fetch('antigravity', run=lambda *a, **k: SimpleNamespace(returncode=0, stdout=out)),
   ['gemini-4-neon-high', 'gemini-5-neon-medium'], 'agy models parsed')
# logged out: no list
eq(MC.fetch('copilot', get=getter({'data': [{'id': 'x'}]}), cred=lambda pid: {}), [], 'copilot logged out lists none')

# fallback: a fetch that fails leaves TIERS (and an older cache) standing
eq(MC.refresh('copilot', get=getter(OSError('offline')), cred=cred), None, 'failed fetch gives None')
eq(MC.models('copilot'), list(CF.TIERS['copilot'].values()), 'no cache: TIERS ids')
eq(CF.model_tiers({})['copilot'], CF.TIERS['copilot'], 'no cache: tiers are TIERS')

# a good fetch is cached for a day
now = time.time()
MC.refresh('copilot', now=now, get=getter({'data': [{'id': 'claude-opus-5.5'}, {'id': 'claude-opus-6.1'}, {'id': 'claude-opus-6'},
                                                     {'id': 'claude-sonnet-6'}, {'id': 'claude-haiku-4'}]}), cred=cred)
eq(MC.cached('copilot', now + 60)[1], True, 'fresh within a day')
eq(MC.cached('copilot', now + MC.DAY + 1)[1], False, 'stale after a day')
eq(MC.models('copilot')[:2], ['claude-opus-5.5', 'claude-opus-6.1'], 'cached list served')
MC.refresh('copilot', get=getter(OSError('offline')), cred=cred)
eq(len(MC.models('copilot')), 5, 'failed refresh keeps the cache')

# the tier rule: newest of the family, a family missing live keeps its built-in id
t = CF.model_tiers({})['copilot']
eq(t['opus'], 'claude-opus-6.1', 'opus: newest claude-opus')
eq(t['sonnet'], 'claude-sonnet-6', 'sonnet: newest claude-sonnet')
eq(t['haiku'], 'claude-haiku-5.5', 'haiku: a live one older than the built-in id is no downgrade')
eq(MC.newest('gpt-4.1', ['gpt-4-0613', 'gpt-4.1', 'gpt-4.1-2025-04-14']), 'gpt-4.1', 'a date is no version; the plain id wins a tie')
eq(MC.tiers(CF.TIERS, {'gemini': ['gemini-pro-latest', 'gemini-flash-latest'], 'codex': ['gpt-6.2-sol', 'gpt-6.4-sol', 'gpt-7-luna']})['codex'],
   {'opus': 'gpt-6.4-sol', 'sonnet': 'gpt-6.1-terra', 'haiku': 'gpt-7-luna'}, 'codex tiers by rule')
eq(MC.tiers(CF.TIERS, {'antigravity': ['gemini-5-hydrogen-high', 'gemini-5-hydrogen-low']})['antigravity']['opus'],
   'gemini-5-hydrogen-high', 'antigravity tier by rule')
eq(MC.family('gemini-4-neon-medium'), ('gemini-neon-medium', (4,)), 'family drops the version')
eq(MC.newest('gemini-4-neon-medium', ['gemini-4-neon-high', 'gemini-5-neon-medium', 'gemini-4-neon-medium']),
   'gemini-5-neon-medium', 'newest same family, not another effort')
eq(MC.newest('gpt-6.2-sol', ['gpt-6.10-sol', 'gpt-6.9-sol']), 'gpt-6.10-sol', 'versions compare as numbers')
eq(CF.model_tiers({'copilot': {'opus': 'mine'}})['copilot']['opus'], 'mine', '[models.tiers] still wins')

raise SystemExit(report([]))
