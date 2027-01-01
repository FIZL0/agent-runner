#!/usr/bin/env python3
"""F106c: the harness loop (agent_runner/harness.mjs), run end to end with a fake provider: a temporary repository,
a slot worktree on task/F1, and the session started from the argv the runner builds for a model on another
provider. Needs node; no network and no real provider."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

from _check import check, eq, git, has, report
from agent_runner import brief as BRIEF, merge as MERGE, slots as SLOTS, state as RS, watch as WATCH  # noqa: E402

from agent_runner import login as L
from agent_runner.config import Config, runner_cmd
from agent_runner.tools import take_end

# The fake provider: each call answers with step N of $FAKE_SCRIPT, N being the assistant messages already in the
# context (so a resumed session goes on where it was), and logs what it was given to $FAKE_LOG.
FAKE = r"""
import fs from 'node:fs';
export default function ({ provider, model }) {
  return {
    async call(context) {
      const steps = JSON.parse(fs.readFileSync(process.env.FAKE_SCRIPT, 'utf8'));
      const n = context.messages.filter((m) => m.role === 'assistant').length;
      fs.appendFileSync(process.env.FAKE_LOG, JSON.stringify({ provider, model, n, tools: context.tools.map((t) => t.name),
        messages: context.messages.map((m) => ({ role: m.role, text: typeof m.content === 'string' ? m.content :
          m.content.map((b) => b.text || b.name || '').join(' ') })) }) + '\n');
      const step = steps[n] || { text: 'nothing more to do' };
      if (step.cap === provider)  // F106g: this provider is at its cap for this step
        return { role: 'assistant', content: [], api: 'fake', provider, model, timestamp: Date.now(),
          stopReason: 'error', errorMessage: '429 You exceeded your current quota' };
      const content = [];
      if (step.text) content.push({ type: 'text', text: step.text });
      (step.calls || []).forEach((c, i) => content.push({ type: 'toolCall', id: `call_${n}_${i}`, name: c[0], arguments: c[1] }));
      return { role: 'assistant', content, api: 'fake', provider, model, timestamp: Date.now(),
        stopReason: step.calls ? 'toolUse' : 'stop', responseId: `resp_${n}_${process.pid}`,
        usage: { input: step.input || 100, output: 20, cacheRead: 0, cacheWrite: 0, totalTokens: 120,
          cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, total: 0.001 } } };
    },
  };
}
"""

MODEL = 'codex:gpt-test'
DONE = shlex.join([*runner_cmd(), 'done', 'F1', 'F1 a'])  # a real `done`, run in the session's worktree


class Env:
    def __init__(self, tmp: Path):
        self.repo = tmp / 'repo'
        self.repo.mkdir()
        git(self.repo, 'init', '-q', '-b', 'main')
        (self.repo / '.gitignore').write_text('.runner/\nrunner.toml\n', encoding='utf-8')  # rewritten per test
        (self.repo / 'README.md').write_text('test\n', encoding='utf-8')
        (self.repo / 'plan').mkdir()
        (self.repo / 'plan' / 'TODO.md').write_text('# TODO\n\n- [ ] **F1** write a.txt | files: a.txt\n', encoding='utf-8')
        git(self.repo, 'add', '.')
        git(self.repo, 'commit', '-qm', 'start')
        self.fake = tmp / 'fake.mjs'
        self.fake.write_text(FAKE, encoding='utf-8')
        self.script, self.log = tmp / 'script.json', tmp / 'calls.jsonl'
        self.configure('')
        self.wt = SLOTS.worktree(1, 'main')
        git(self.wt, 'checkout', '-q', '-B', 'task/F1', 'main')

    def configure(self, run: str, models: str = ''):
        (self.repo / 'runner.toml').write_text(f'[run]\n{run}\n' + ('' if 'acp' in run else 'acp = false\n') + (f'\n[models]\n{models}' if models else ''),
                                               encoding='utf-8')
        RS.init(self.repo)
        RS.share(C=Config(self.repo))

    def session(self, steps: list, prompt: str = 'do task F1', sid: str = '', resume: bool = False, idle: int = 1,
                stdin: str = '') -> tuple[subprocess.CompletedProcess, str, list[dict]]:
        """Run one harness session to its end; (the process, its session id, the provider calls it made)."""
        self.script.write_text(json.dumps(steps), encoding='utf-8')
        self.log.write_text('', encoding='utf-8')
        sid = sid or f'sid-{time.time_ns()}'
        argv = SLOTS.agent_argv(prompt, sid, MODEL, idle, 'slot1', resume, cwd=self.wt)
        env = {k: v for k, v in os.environ.items() if k != 'AGENT_RUNNER_CONFIG'}
        env.update(SLOTS.env_vars(SLOTS.slot_env(1)), AGENT_RUNNER_HARNESS_PROVIDER=str(self.fake),
                   FAKE_SCRIPT=str(self.script), FAKE_LOG=str(self.log))
        p = subprocess.run(argv, cwd=str(self.wt), env=env, input=stdin, capture_output=True, text=True, timeout=120)
        calls = [json.loads(l) for l in self.log.read_text(encoding='utf-8').splitlines() if l.strip()]
        return p, sid, calls

    def entries(self, sid: str) -> list[dict]:
        return list(SLOTS.entries(sid))


def done_mark() -> Path:
    """Slot 1's `finished_mark`, in the test's repository (`finished_mark` itself reads the working directory's)."""
    return RS.C.notes('slot1.finished')


def results(entries: list[dict]) -> list[dict]:
    return [b for e in entries if e['type'] == 'user' and isinstance(e['message']['content'], list)
            for b in e['message']['content'] if b.get('type') == 'tool_result']


def test_routing(env: Env):
    argv = SLOTS.agent_argv('p', 'sid-x', MODEL, 90, 'slot1', cwd=env.wt)
    check(argv[1].endswith('harness.mjs') and argv[argv.index('--model') + 1] == MODEL and
          argv[argv.index('--session-id') + 1] == 'sid-x' and '--remote-control' not in ' '.join(argv),
          'a model on another provider than claude starts the harness loop, with no Remote Control', argv)
    eq(SLOTS.sids(argv), ['sid-x'], 'and its session id reads off its argv as a Claude session\'s does')
    check(SLOTS.agent_argv('p', 'sid-y', 'opus', 90, 'slot1', cwd=env.wt)[0] != argv[0], 'a claude model still runs Claude Code')
    env.configure('', models='local = true\n\n[models.providers.acme]\nkind = "openai"\n'
                      'url = "https://api.acme.example/v1"\nkey_env = "ACME_KEY"\n')
    try:
        local = SLOTS.agent_argv('p', 'sid-l', 'ollama:llama3:8b', 90, 'slot1', cwd=env.wt)
        check(local[1].endswith('harness.mjs') and 'ollama:llama3:8b' in local and '--provider' not in local,
              'ollama (with [models] local = true) runs in the harness loop, its model whole', local)
        own = SLOTS.agent_argv('p', 'sid-a', 'acme:gpt-x', 90, 'slot1', cwd=env.wt)
        given = json.loads(own[own.index('--provider') + 1]) if '--provider' in own else {}
        check(own[1].endswith('harness.mjs') and given.get('url') == 'https://api.acme.example/v1'
              and given.get('key_env') == 'ACME_KEY' and given.get('kind') == 'openai',
              'a [models.providers] provider runs there too, handed its kind, url and key_env (never a key)', own)
    finally:
        env.configure('')
    check(not SLOTS.on_harness('acme:gpt-x'), 'with no such provider in the config, acme:gpt-x is no harness model')
    with mock.patch.dict(RS.C.run, fix_model='gemini:pro'):
        fix = SLOTS.backend().fix_cmd('fix it')
        check(fix[1].endswith('harness.mjs') and '--once' in fix and 'gemini:pro' in fix,
              'a fix session on another provider runs the harness loop once', fix)
        eq(SLOTS.backend().fork_flags('sid-x'), [], 'and starts fresh, not as a copy of a Claude session')


def test_finish(env: Env):
    p, sid, calls = env.session([
        {'text': 'working', 'calls': [['write', {'path': 'a.txt', 'content': 'hello\n'}],
                                      ['bash', {'command': 'git add a.txt && git commit -qm "F1 a" && cat a.txt'}]]},
        {'calls': [['bash', {'command': DONE}]]},
        {'calls': [['finish', {'summary': 'wrote a.txt'}]]},
        {'text': 'should never be asked'},
    ], idle=30)
    done_mark().unlink()
    eq(p.returncode, 0, 'a session that calls finish exits 0')
    check(len(calls) == 3, 'finish ends it: no model call after it, though idle is 30 s', calls[-1]['messages'][-1])
    eq((env.wt / 'a.txt').read_text(encoding='utf-8'), 'hello\n', 'write wrote the file in the worktree')
    eq(calls[0]['tools'], ['bash', 'read', 'edit', 'write', 'finish', 'ask', 'publish_page'], 'the session\'s tools')
    eq(calls[0]['provider'], 'codex', 'the provider is the role\'s')
    end = take_end(1, RS.C)
    eq((end.get('how'), end.get('tid'), end.get('text')), ('finish', 'F1', 'wrote a.txt'),
       'it left the end mark `run finish` leaves, read as a Claude session\'s')
    es = env.entries(sid)
    eq(SLOTS.transcript(sid), str(RS.C.notes('harness-sessions') / f'{sid}.jsonl'), 'the transcript is under harness-sessions')
    check([e['type'] for e in es][:2] == ['user', 'assistant'] and es[1]['message']['content'][1]['type'] == 'tool_use'
          and es[1]['message']['stop_reason'] == 'tool_use' and es[0]['sessionId'] == sid,
          'its entries are in Claude\'s shape', es[:2])
    has(results(es)[1]['content'], r'hello', 'a tool result is a tool_result block with the output')
    eq(SLOTS.task_spend(sid), (360, 0.003), 'spend reads its usage as a Claude session\'s (3 calls of 120 tokens)')
    has(WATCH.stats(sid), r'3 calls', 'and so does the exit line\'s stats')
    eq(MERGE.last_words(sid), 'working', 'and its last words')


def test_finish_refused(env: Env):
    """B155: the finish tool refuses until `done` (or `done --blocked`) has run for the task."""
    finish = ['finish', {'summary': 'cannot be completed without the code word'}]
    git(env.wt, 'checkout', '-q', '-B', 'task/F1', 'main')  # F1 open again: test_finish's `done` ticked it
    for done, what in ((DONE, '`done`'), (DONE + ' --blocked "needs the code word"', '`done --blocked`')):
        p, sid, calls = env.session([{'calls': [finish]}, {'calls': [['bash', {'command': done}]]},
                                     {'calls': [finish]}, {'text': 'should never be asked'}], idle=30)
        rs = results(env.entries(sid))
        check(rs[0]['is_error'] and 'done F1' in rs[0]['content'] and '--blocked' in rs[0]['content']
              and 'ask tool' in rs[0]['content'], 'finish with no done is refused, naming done and ask', rs[0])
        has(calls[1]['messages'][-1]['text'], r'finish refused', 'and the loop goes on, the model told why')
        check(done_mark().exists() and not rs[1]['is_error'], f'then {what} runs', rs[1])
        eq((p.returncode, len(calls), take_end(1, RS.C).get('how')), (0, 3, 'finish'), f'and finish after {what} ends it')
        done_mark().unlink()
        git(env.wt, 'checkout', '-q', '-B', 'task/F1', 'main')
    p, sid, calls = env.session([{'calls': [finish]}, {'calls': [['ask', {'question': 'What is the code word? [Swordfish (recommended) / Open sesame]'}]]},
                                 {'text': 'should never be asked'}], idle=30)
    eq((p.returncode, len(calls), take_end(1, RS.C).get('how')), (0, 2, 'ask'), 'ask still ends it with no done')


def test_ask(env: Env):
    p, sid, calls = env.session([{'calls': [['ask', {'question': 'Which of the two? [The first (recommended) / The second]'}]]},
                                 {'text': 'should never be asked'}], idle=30)
    eq((p.returncode, len(calls)), (0, 1), 'a session that calls ask ends after it')
    end = take_end(1, RS.C)
    eq((end.get('how'), end.get('tid')), ('ask', 'F1'), 'with the end mark `run ask` leaves')
    from agent_runner import asks
    with mock.patch.object(asks, 'block_asks', lambda branch: None):
        check(asks.park_asked(1, 'F1', sid, end['text'], 'main'), 'the run parks the task as it parks a Claude one')
    check(bool(git(env.repo, 'branch', '--list', 'asked/F1')) and RS.C.notes('F1.ask').exists(),
          'its work kept on asked/F1, its session noted for the answer')
    check(SLOTS.move_transcript(sid, env.wt), 'and the answer can resume its session from any slot')
    git(env.wt, 'checkout', '-q', '-B', 'task/F1', 'main')
    git(env.repo, 'branch', '-D', 'asked/F1')
    RS.C.notes('F1.ask').unlink()


def test_fallback(env: Env):
    env.configure('', models='fallback = ["sonnet", "gemini:pro-test"]\n')
    try:
        argv = SLOTS.agent_argv('p', 'sid-f', MODEL, 90, 'slot1', cwd=env.wt)
        chain = json.loads(argv[argv.index('--fallback') + 1]) if '--fallback' in argv else []
        eq([c['model'] for c in chain], [], 'a claude entry first in the chain: nothing to switch to in-session')
        env.configure('', models='fallback = ["gemini:pro-test", "sonnet"]\n')
        done_mark().touch()  # as a `done` leaves it
        p, sid, calls = env.session([
            {'text': 'working', 'calls': [['bash', {'command': 'echo one'}]]},
            {'cap': 'codex', 'calls': [['finish', {'summary': 'done on gemini'}]]},
        ])
        eq(p.returncode, 0, 'a session whose provider hits its cap goes on and finishes')
        take_end(1, RS.C)  # its finish mark, read as the run reads it
        done_mark().unlink()
        eq([(c['provider'], c['n']) for c in calls], [('codex', 0), ('codex', 1), ('gemini', 1)],
           'the cap on codex switches the same session to gemini, which gets the whole conversation so far')
        has(calls[-1]['messages'][-1]['text'], r'one', 'with the tool results the codex turns made')
        eq(RS.C.notes(f'{sid}.model').read_text(encoding='utf-8'), 'gemini:pro-test',
           'the session\'s model is noted for the runner')
        from agent_runner import fallback as FB
        check('codex' in FB.capped_now(), 'and codex is noted capped, so new tasks start down the chain')
        from agent_runner import login
        with mock.patch.object(login, 'missing', lambda m, c: ''):
            eq(FB.start_model(MODEL), 'gemini:pro-test', 'a new codex task starts on gemini while codex is capped')
        with mock.patch.object(login, 'missing', lambda m, c: m.partition(':')[0]):
            eq(FB.start_model(MODEL), MODEL, 'but not while gemini has no login')
        has(json.dumps(env.entries(sid)), r'hit its cap', 'the transcript says the session switched')
        RS.C.notes('capped.json').unlink()
        eq(FB.start_model(MODEL), MODEL, 'once the cap is gone, new tasks go back to the first')
        env.configure('')
        p, sid, calls = env.session([{'cap': 'codex', 'text': 'never'}])
        eq((p.returncode, [c['provider'] for c in calls]), (1, ['codex']),
           'with no chain a cap ends the session as before')
        check('codex' in FB.capped_now(), 'and still notes codex capped, so it is held, not retried (B928)')
        has(json.dumps(env.entries(sid)), r'no fallback model', 'the transcript says the cap ended it')
    finally:
        RS.C.notes('capped.json').unlink(missing_ok=True)
        env.configure('')


def test_fence(env: Env):
    outside = env.repo / 'outside.txt'
    p, sid, calls = env.session([
        {'calls': [['bash', {'command': 'git push origin HEAD'}],
                   ['write', {'path': str(outside), 'content': 'no\n'}],
                   ['edit', {'path': str(env.repo / 'README.md'), 'old_string': 'test', 'new_string': 'x'}],
                   ['read', {'path': str(env.repo / 'README.md')}]]},
        {'text': 'done looking'},
    ])
    eq(p.returncode, 0, 'the session ends after its idle time with nothing told')
    rs = results(env.entries(sid))
    check(rs[0]['is_error'] and 'git fence' in rs[0]['content'] and 'git push' in rs[0]['content'],
          'a git push is denied by the git fence', rs[0])
    check(rs[1]['is_error'] and 'git fence' in rs[1]['content'] and not outside.exists(),
          'a write outside the worktree (the main checkout) is denied, and nothing is written', rs[1])
    check(rs[2]['is_error'] and (env.repo / 'README.md').read_text(encoding='utf-8') == 'test\n',
          'and an edit there', rs[2])
    check(not rs[3]['is_error'] and 'test' in rs[3]['content'], 'reading there is allowed', rs[3])
    has(calls[1]['messages'][-4]['text'], r'git fence', 'the model is told why')
    from agent_runner import slots
    with mock.patch.object(slots, 'fence_argv', lambda: [sys.executable, '-c', 'raise SystemExit(3)']):
        p, sid, _ = env.session([{'calls': [['write', {'path': 'b.txt', 'content': 'no\n'}]]}, {'text': 'ok'}])
    rs = results(env.entries(sid))
    check(rs[0]['is_error'] and 'could not run' in rs[0]['content'] and not (env.wt / 'b.txt').exists(),
          'a fence that cannot run denies the call: it never fails open', rs[0])


def test_budget(env: Env):
    env.configure('task_tokens = 1000')
    try:
        p, sid, calls = env.session([{'input': 5000, 'calls': [['bash', {'command': 'echo spent'}]]},
                                     {'text': 'should never be asked'}], idle=30)
    finally:
        env.configure('')
    eq((p.returncode, len(calls)), (0, 1), 'past [run] task_tokens it stops before its next model call')
    has(SLOTS.budget_mark('F1'), r'past \[run\] task_tokens \(1,000\)', 'and leaves the budget mark the run parks it by')
    RS.C.notes('F1.budget').unlink()
    es = env.entries(sid)
    check(es[-1]['type'] == 'system' and 'task_tokens' in es[-1]['message']['content'], 'its transcript says why')
    check(results(es) and 'spent' in results(es)[0]['content'], 'the tool call of the last turn still ran')


def test_context_warn(env: Env):
    """F177: told once, at a turn's end, that its context is full; a resume does not tell it again."""
    steps = [{'input': 5000, 'calls': [['bash', {'command': 'echo mid'}]]}, {'text': 'turn over'}, {'text': 'went on'}]
    env.configure('context_warn = 2')
    try:
        p, sid, calls = env.session(steps)
        eq((p.returncode, len(calls)), (0, 3), 'one more turn, and it is not stopped')
        check('context_warn' not in calls[1]['messages'][-1]['text'], 'nothing is said in the middle of a turn')
        has(calls[2]['messages'][-1]['text'], r'context is 5k tokens.*\(2k\).*task/F1.*plan add F1', 'said at its end')
        p, _, calls = env.session(steps + [{'text': 'resumed'}] * 2, prompt='go on', sid=sid, resume=True)
        eq(len(calls), 1, 'once: not again when it is resumed')
    finally:
        env.configure('')


def test_resume(env: Env):
    steps = [{'text': 'first answer'}, {'text': 'second answer'}]
    p, sid, calls = env.session(steps, prompt='the first message')
    eq((p.returncode, len(calls)), (0, 1), 'a session that ends its turn ends after idle')
    p, _, calls = env.session(steps, prompt='the runner resumed this session', sid=sid, resume=True)
    check(p.returncode == 0, 'a resumed session runs', p.stderr)
    eq([(m['role'], m['text']) for m in calls[0]['messages']],
       [('user', 'the first message'), ('assistant', 'first answer'), ('user', 'the runner resumed this session')],
       'it keeps its history, and the new message comes after it')
    eq(MERGE.last_words(sid), 'second answer', 'one transcript for both')
    try:
        SLOTS.agent_argv('go on', 'no-such-session', MODEL, 1, 'slot1', True, cwd=env.wt)
        refused = ''
    except FileNotFoundError as e:
        refused = str(e)
    has(refused, r'harness session no-such-session is missing', 'a resume with no transcript is refused, as Pi\'s is')


def test_tell(env: Env):
    for end in ('\n',) if os.name == 'nt' else ('\n', '\r\n'):  # B150: Windows' text pipe turns \n into \r\n itself
        p, sid, calls = env.session([{'text': 'one'}, {'text': 'two'}],
                                    stdin=f'\x1b[200~please also{end}update the docs\x1b[201~\r')
        told = [m['text'] for c in calls for m in c['messages'] if m['role'] == 'user']
        check('please also\nupdate the docs' in told, 'a tell typed into its terminal goes in as a user message, whole', told)


def test_brief(env: Env):
    """F132: a harness loop session has no Agent tool, so its brief hands nothing to a subagent."""
    env.configure('review = true', models='review = "sonnet"\ndocs = "haiku"\n')
    try:
        claude = BRIEF.prompt_for('F1', 1, 2, env.wt, 'main', 'opus')
        has(claude, 'subagent_type "docs"', 'a Claude Code session is told to hand docs to the docs subagent')
        has(claude, 'subagent_type "review"', 'and to give the spec review to the review subagent')
        loop = BRIEF.prompt_for('F1', 1, 2, env.wt, 'main', MODEL)
        check('subagent_type "docs"' not in loop and 'docs` subagent' not in loop,
              'a harness loop session\'s brief leaves out the docs subagent', loop[-3000:])
        check('Agent tool' not in loop and 'subagent_type' not in loop,
              'and names no Agent tool or subagent for the review', loop[-3000:])
        has(loop, r'review F1 --base main`', 'its spec review is a fresh one-shot (F406e)')
        has(loop, 'review your own work as a fresh reader would', 'and a self-review when that does not run')
        check('`--review skipped`' in loop, 'that still asks for done\'s --review flag')
        eq(BRIEF.prompt_for('F1', 1, 2, env.wt, 'main'), claude, 'no model given reads as Claude Code')
    finally:
        env.configure('')


def test_no_pi(env: Env):
    """F106d: the Pi backend is gone; a file that still names it is told the [models] provider form instead."""
    for run in ('backend = "pi"', 'agent = "my-wrapper"\nbackend = "pi"'):
        try:
            env.configure(run)
        except SystemExit as e:
            has(str(e), r'Pi backend is gone.*\[models\].*"<provider>:<model>".*copilot:<model>',
                f'{run!r} is refused, naming the [models] provider form')
        else:
            check(False, f'{run!r} must be refused')
    with mock.patch.dict(os.environ, AGENT_RUNNER_BACKEND='pi'):
        try:
            env.configure('')
        except SystemExit as e:
            has(str(e), r'AGENT_RUNNER_BACKEND=pi.*Pi backend is gone.*\[models\]', 'so is AGENT_RUNNER_BACKEND=pi')
        else:
            check(False, 'AGENT_RUNNER_BACKEND=pi must be refused')
    for agent in ('pi', '/opt/bin/pi', 'pi.cmd', 'copilot', 'C:\\\\tools\\\\copilot.exe'):  # B764b: it loads, and says so
        env.configure(f'agent = "{agent}"')
        has(RS.C.agent_problem, r'was removed: set it to "claude".*\[models\] as "<provider>:<model>"',
            f'agent = {agent!r} (a removed backend) points to the [models] provider form')
    try:
        env.configure('backend = "claude"')
        check(any('[run] backend is ignored' in w for w in RS.C.warnings),
              'an old backend = "claude" is ignored, with a warning', RS.C.warnings)
        env.configure('')
        eq((RS.C.run['agent'], RS.C.run['backend'], RS.C.run['model'], RS.C.run['fix_model']),
           ('claude', 'claude', 'opus', 'opus'), 'an unconfigured repository runs Claude Code on its defaults')
        flags = SLOTS.agent_flags('sid', 'opus', 90)
        check(flags[:2] == ['--session-id', 'sid'] and '--settings' in flags and '--print' not in flags,
              'Claude Code keeps its interactive session flags and Stop hooks')
        eq(SLOTS.agent_flags('sid', 'opus', 90, resume=True)[:2], ['--resume', 'sid'], 'and its resume flags')
        env.configure('\n[git]\npush = false')
        p = BRIEF.prompt_for('F1', 1, 1, env.wt, 'main', MODEL)
        check('Pushing is off' in p and 'pushes task/' not in p,
              'with [git] push = false a harness session is told pushing is off, not that done pushes')
        check(not any(e.startswith('GIT_CONFIG_') for e in SLOTS.slot_env(1)),
              'and gets no no-push git config: the git fence holds every session')
    finally:
        env.configure('')


# F406b: a GitHub Enterprise Server in front of Pi's real login package, loaded before the harness (node --import):
# every fetch is logged; corp.ghe.com and its subdomains answer, any other host fails. Its token names a proxy
# off the domain, as the package follows on its own. With GHE_RACE, another session refreshes the token (that file's
# auth.json) just as this one takes the lock to refresh it.
GHE = r"""
import fs from 'node:fs';
const json = (o) => new Response(JSON.stringify(o), { headers: { 'content-type': 'application/json' } });
globalThis.fetch = async (input, init) => {
  const u = new URL(typeof input === 'string' ? input : input.url || input.href);
  const bearer = new Headers(init?.headers || input.headers).get('authorization') || '';
  fs.appendFileSync(process.env.GHE_LOG, JSON.stringify({ host: u.host, path: u.pathname, bearer }) + '\n');
  if (u.host !== 'corp.ghe.com' && !u.host.endsWith('.corp.ghe.com')) throw new Error(`off the domain: ${u.host}`);
  if (u.pathname === '/login/device/code') return json({ device_code: 'dev', user_code: 'ABCD-1234',
    verification_uri: 'https://corp.ghe.com/login/device', interval: 1, expires_in: 60 });
  if (u.pathname === '/login/oauth/access_token') return json({ access_token: 'gh-REFRESH' });
  if (u.pathname === '/copilot_internal/v2/token') return json({ expires_at: Math.floor(Date.now() / 1000) + 3600,
    token: 'tid=1;exp=2' + (process.env.GHE_PROXY ? `;proxy-ep=${process.env.GHE_PROXY}` : '') });
  if (u.pathname === '/models') return json({ data: [{ id: process.env.GHE_MODEL, model_picker_enabled: true,
    policy: { state: process.env.GHE_POLICY || 'enabled' }, capabilities: { supports: { tool_calls: true } } }] });
  if (u.pathname.endsWith('/policy')) return json({});
  if (u.pathname === '/chat/completions') return new Response('data: ' + JSON.stringify({ id: 'c1', model: process.env.GHE_MODEL,
    choices: [{ index: 0, delta: { role: 'assistant', content: 'hello from corp' }, finish_reason: 'stop' }],
    usage: { prompt_tokens: 3, completion_tokens: 2, total_tokens: 5 } }) + '\n\ndata: [DONE]\n\n',
    { headers: { 'content-type': 'text/event-stream' } });
  return new Response('not found', { status: 404 });
};
if (process.env.GHE_RACE) {
  const mkdir = fs.mkdirSync;
  fs.mkdirSync = (dir, ...rest) => {
    const made = mkdir(dir, ...rest);
    if (String(dir).endsWith('auth.json.lock')) fs.copyFileSync(process.env.GHE_RACE, String(dir).slice(0, -5));
    return made;
  };
}
"""


def test_enterprise(tmp: Path):
    """F406b: Copilot on a GitHub Enterprise domain: login, refresh, model list and a model call, none off it."""
    js = Path(SLOTS.__file__).with_name('harness.mjs')
    eq([L.enterprise_host(t) for t in ('corp.ghe.com', ' https://Corp.ghe.com/ ', 'corp.ghe.com/', '', 'https://github.com/', 'http://[')],
       ['corp.ghe.com', 'corp.ghe.com', 'corp.ghe.com', '', '', 'http://['], 'a domain is trimmed to its host')
    has(L.login_of('copilot', {}, {'github-copilot': {'type': 'oauth', 'enterpriseUrl': 'https://corp.ghe.com/'}})[1],
        r'GitHub Enterprise corp\.ghe\.com\)', 'login_of names the host')
    version = re.search(r"PI_AI_VERSION = '([^']+)'", js.read_text(encoding='utf-8')).group(1)
    modules = Path(os.environ.get('AGENT_RUNNER_HARNESS_MODULES') or
                   Path.home() / '.cache' / 'agent-runner' / f'harness-{version}')
    catalog = modules / 'node_modules/@earendil-works/pi-ai/dist/providers/data/github-copilot.json'
    if not catalog.exists():
        print(f"  skip: the login package is not installed in {modules} (a harness session installs it)")
        return
    ids = [k.removeprefix('chat:') for k in json.loads(catalog.read_text(encoding='utf-8'))['openai-completions']]
    model, other = ids[0], ids[1]
    ghe, log, pi = tmp / 'ghe.mjs', tmp / 'ghe.jsonl', tmp / 'ghe-pi'
    ghe.write_text(GHE, encoding='utf-8')
    auth = pi / 'auth.json'
    env = {k: v for k, v in os.environ.items()
           if k not in ('AGENT_RUNNER_HARNESS_PROVIDER', 'AGENT_RUNNER_HARNESS_LOGIN', 'COPILOT_GITHUB_TOKEN')}
    env.update(PI_CODING_AGENT_DIR=str(pi), AGENT_RUNNER_HARNESS_MODULES=str(modules), GHE_LOG=str(log), GHE_MODEL=model,
               NODE_OPTIONS=f'--import={ghe.as_uri()}')

    def cred() -> dict:
        return json.loads(auth.read_text(encoding='utf-8'))['github-copilot']

    def seen() -> list[str]:
        """The addresses asked since the last look, in order."""
        out = [json.loads(l) for l in log.read_text(encoding='utf-8').splitlines()] if log.exists() else []
        log.write_text('', encoding='utf-8')
        check(all(r['host'] == 'corp.ghe.com' or r['host'].endswith('.corp.ghe.com') for r in out),
              'nothing goes off the domain', out)
        return [r['host'] + r['path'] for r in out]

    def login(domain: str, **more) -> None:
        with mock.patch.dict(os.environ, {**env, **more}):
            ok, where = L.harness_login('copilot', None, domain, say=lambda s: None)
        check(ok, f'the login on {domain} is stored', where)

    def session(m: str, **more) -> subprocess.CompletedProcess:
        prompt = tmp / 'ghe-prompt.txt'
        prompt.write_text('say hello', encoding='utf-8')
        argv = ['node', str(js), '--session-id', f'ghe-{time.time_ns()}', '--model', f'copilot:{m}', '--notes',
                str(tmp / 'ghe-notes'), '--prompt-file', str(prompt), '--once', '--tools', 'read']
        return subprocess.run(argv, cwd=str(tmp), env={**env, **more}, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=120)

    copilot = 'copilot-api.corp.ghe.com'
    signin = ['corp.ghe.com/login/device/code', 'corp.ghe.com/login/oauth/access_token',
              'api.corp.ghe.com/copilot_internal/v2/token']
    for proxy in ('', 'proxy.enterprise.githubcopilot.com'):
        what = f'(a token naming {proxy})' if proxy else '(a token naming no proxy)'
        login('https://corp.ghe.com/', GHE_PROXY=proxy, GHE_POLICY='unconfigured')
        eq(seen(), [*signin, f'{copilot}/models', f'{copilot}/models/{model}/policy'], f'login asks only the domain {what}')
        eq(cred().get('enterpriseUrl'), 'corp.ghe.com', 'and stores its host')
        c = {**cred(), 'expires': 1, 'enterpriseUrl': 'https://corp.ghe.com/'}  # as an older login may hold it
        auth.write_text(json.dumps({'github-copilot': c}), encoding='utf-8')
        p = session(model, GHE_PROXY=proxy)
        check('hello from corp' in p.stdout, f'the session answers {what}', p.stdout + p.stderr)
        eq(seen(), ['api.corp.ghe.com/copilot_internal/v2/token', f'{copilot}/models', f'{copilot}/chat/completions'],
           f'the refresh, the model list and the call ask only the domain {what}')
        check(cred()['expires'] > time.time() * 1000 and cred()['enterpriseUrl'] == 'corp.ghe.com',
              'the refreshed login keeps the domain', cred())
    fresh = auth.read_text(encoding='utf-8')  # B771: a second refresh finds the first one's fresh token
    race = tmp / 'ghe-race.json'
    race.write_text(fresh, encoding='utf-8')
    auth.write_text(json.dumps({'github-copilot': {**cred(), 'expires': 1}}), encoding='utf-8')
    p = session(model, GHE_RACE=str(race))
    check('hello from corp' in p.stdout, "the session answers on the other session's token", p.stdout + p.stderr)
    eq(seen(), [f'{copilot}/chat/completions'], 'and does not refresh again')
    eq(auth.read_text(encoding='utf-8'), fresh, 'and the login is still there')
    # F501 (issue #9): a Pi session is half way through writing auth.json as a resumed session reads it
    auth.write_text(fresh[:len(fresh) // 2], encoding='utf-8')
    timer = threading.Timer(1.0, lambda: auth.write_text(fresh, encoding='utf-8'))
    timer.start()
    p = session(model)
    timer.join()
    check('hello from corp' in p.stdout, 'a half-written login is read again, not taken for none', p.stdout + p.stderr)
    seen()
    login('corp.ghe.com', GHE_PROXY='proxy.corp.ghe.com')
    check('api.corp.ghe.com/models' in seen(), "a token's own address on the domain is kept")
    p = session(other)
    check(p.returncode == 2, 'a model the domain does not list is refused', p.stdout + p.stderr)
    has(p.stderr, rf'has no model {re.escape(other)}; it has: {re.escape(model)}$', 'with the ones it lists')
    seen()


def test_tool_tally(env: Env):
    """F464: a run of tool calls shows as one collapsed line, 'Ran 3 shell commands', not a '· bash:' line each."""
    p, sid, calls = env.session([
        {'calls': [['bash', {'command': 'echo one'}], ['bash', {'command': 'echo two'}]]},
        {'calls': [['bash', {'command': 'echo three'}], ['read', {'path': 'README.md'}]]},
        {'text': 'all three ran'},
    ], idle=1)
    out = p.stdout
    check(out.count('Ran 3 shell commands, read 1 file') == 1, 'one line for the run of calls', out)
    check('· bash' not in out and 'echo two' not in out, 'no line per call on screen', out)
    check(out.index('Ran 3') < out.index('all three ran'), 'the reply comes after the tally', out)
    check(any('echo three' in json.dumps(e) for e in env.entries(sid)), 'the transcript keeps the full calls')


def test_tally_calls(env: Env):
    """F489: the tally keeps each call (its tool, argument, ok and first output lines), and Ctrl+O lists them."""
    src = (Path(SLOTS.__file__).parent / 'harness.mjs').read_text(encoding='utf-8')
    start = src.index('const TALLY = ')
    end = src.index('\n}\n', src.index('export function callLines')) + 3
    js = src[start:end].replace('export ', '') + """
const out = {s: '', write(x) { this.s += x; }}, t = new Tally(out, false);
const k = t.add('read', {path: 'README.md'}); t.done(k, 'line 1\\nline 2', false);
for (const c of ['echo one', 'echo two', 'false']) { const x = t.add('bash', {command: c}); t.done(x, c === 'false' ? 'exit code 1' : c.slice(5), c === 'false'); }
t.end(); out.s = ''; t.expand();
console.log(JSON.stringify({last: t.last, shown: out.s}));"""
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
    got = json.loads(r.stdout or 'null') or {}
    calls = got.get('last') or []
    check(len(calls) == 4, 'a tally of 1 read and 3 bash calls keeps 4 entries', r.stderr)
    eq([(c['tool'], c['arg'], c['ok']) for c in calls], [('read', 'README.md', True), ('bash', 'echo one', True),
       ('bash', 'echo two', True), ('bash', 'false', False)], 'each with its tool, argument and ok or failed')
    eq(calls[0]['out'], 'line 1\nline 2', 'and its first lines of output')
    shown = got.get('shown', '')
    check('Read(README.md)' in shown and 'Bash(echo two)' in shown and 'Bash(false) failed' in shown and '⎿  line 1' in shown,
          'Ctrl+O lists the calls', shown)


def test_chat_echo(env: Env):
    """B855: a message typed into a chat's terminal shows once, not again as '> message'."""
    if os.name == 'nt':
        return
    import pty, select
    env.script.write_text(json.dumps([{'text': 'the answer'}]), encoding='utf-8')
    argv = SLOTS.agent_argv('', f'sid-{time.time_ns()}', MODEL, 1, 'slot1', False, cwd=env.wt) + ['--chat']
    e = {k: v for k, v in os.environ.items() if k != 'AGENT_RUNNER_CONFIG'}
    e.update(SLOTS.env_vars(SLOTS.slot_env(1)), AGENT_RUNNER_HARNESS_PROVIDER=str(env.fake),
             FAKE_SCRIPT=str(env.script), FAKE_LOG=str(env.log))
    master, slave = pty.openpty()
    p = subprocess.Popen(argv, cwd=str(env.wt), env=e, stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    out, deadline, sent = b'', time.time() + 60, 0
    while time.time() < deadline:
        r, _, _ = select.select([master], [], [], 0.5)
        if r:
            try:
                out += os.read(master, 4096)
            except OSError:
                break
        if sent == 0 and b'\x1b[?2004h' in out:
            time.sleep(1)
            os.write(master, b'hello there\r')
            sent = 1
        elif sent == 1 and b'the answer' in out:
            os.write(master, b'\x04')
            sent = 2
        if p.poll() is not None and not r:
            break
    p.kill()
    p.wait()
    os.close(master)
    text = out.decode('utf-8', 'replace')
    check('the answer' in text, 'the chat answered', text)
    check('(waiting for you)' not in text, 'no waiting line after a turn', text)
    eq(text.count('❯ hello there'), 1, 'the sent message shows once, as saidLines')
    check('\r\x1b[2K' in text, 'the raw echo is erased', text)


def test_said_lines(env: Env):
    """B861: the person's message shows as Claude Code draws it: '❯ ', every line, on the colour-237 band."""
    src = (Path(SLOTS.__file__).parent / 'harness.mjs').read_text(encoding='utf-8')
    start = src.index('export function saidLines')
    body = src[start:src.index('\n}\n', start) + 3].replace('export ', '')
    js = body + "console.log(JSON.stringify(saidLines('first line\\n' + 'y'.repeat(50), 42)));"
    out = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=30).stdout)
    rows = out.split('\n')[1:]
    eq(len(rows), 3, 'every line shows, a long one wrapped')
    check(all(r.startswith('\x1b[48;5;237m') and r.endswith('\x1b[0m') for r in rows), 'each row is on the highlight band', rows)
    check(rows[0].startswith('\x1b[48;5;237m❯ first line ') and rows[1].startswith('\x1b[48;5;237m  y'), 'the first row has the ❯ mark', rows)
    eq(len(rows[0]), len(rows[2]), 'rows are padded to one width')
    check(all(len(r) - len('\x1b[48;5;237m\x1b[0m') < 42 for r in rows), 'no row fills the last column', rows)
    # BUG7: a typed numbered list wider than the window wraps at words, one break per line, even indents
    js = body + ("console.log(JSON.stringify(saidLines('1. the first item could be longer than the window and wraps here\\n"
                 "2. and the second item is also quite long so that it wraps\\n3. third', 40)));")
    out = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=30).stdout)
    rows = [r[len('\x1b[48;5;237m'):-len('\x1b[0m')].rstrip() for r in out.split('\n')[1:]]
    check(all(r for r in rows), 'no blank line between the typed lines', rows)
    words = ' '.join(r[2:] for r in rows).split()
    check({'could', 'and', 'the'} <= set(words) and 'th' not in words, 'no word split at the edge', rows)
    eq([r[:2] for r in rows], ['❯ '] + ['  '] * (len(rows) - 1), 'every row after the first hangs 2 columns in')
    check(all(r[2] != ' ' for r in rows), 'continuation rows are not indented further', rows)
    eq(sum(r[2:3].isdigit() for r in rows), 3, 'each item starts its own row')


def test_reply_lines(env: Env):
    """F483: the model's reply shows as Claude Code draws it: '● ', markdown rendered, wrapped with a hanging indent."""
    src = (Path(SLOTS.__file__).parent / 'harness.mjs').read_text(encoding='utf-8')
    start = src.index('const visible = ')
    end = src.index('function redrawn')
    js = src[start:end].replace('export ', '') + (
        "console.log(JSON.stringify([replyLines('## Plan\\nSome **bold** and *it* and `code` ' + 'word '.repeat(12)"
        " + '\\n- item ' + 'long '.repeat(10), 40), doneLine(65000, new Date(2026, 0, 1, 9, 5)), replyLines('`__init__` x', 40)]));")
    run = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
    out, done, code = json.loads(run.stdout)
    eq(code, '● \x1b[36m__init__\x1b[39m x', 'inline code is kept as written')
    rows = out.split('\n')
    eq(rows[0], '● \x1b[1mPlan\x1b[22m', 'a heading is bold, after the reply marker')
    check('\x1b[1mbold\x1b[22m' in rows[1] and '\x1b[3mit\x1b[23m' in rows[1] and '\x1b[36mcode\x1b[39m' in rows[1], 'inline markdown is rendered', rows)
    check(rows[2].startswith('  word'), 'a wrapped line hangs under the text', rows)
    item = [i for i, r in enumerate(rows) if r.startswith('  - item')][0]
    check(rows[item + 1].startswith('    long'), 'a list item wraps under its text', rows)
    check(all(len(r.replace('\x1b[1m', '').replace('\x1b[22m', '').replace('\x1b[3m', '').replace('\x1b[23m', '').replace('\x1b[36m', '').replace('\x1b[39m', '')) <= 40 for r in rows), 'rows fit the width', rows)
    eq(done, '\x1b[2m✻ Worked for 1m 5s · done 09:05\x1b[22m', 'the turn ends with a dim done line')


def test_redraw_rewraps(env: Env):
    """B946: a pasted prompt of 85-column lines, sent while the terminal was narrow, is wrapped again at the new
    columns when the screen is redrawn: no row of the band holds one lone word."""
    src = (Path(SLOTS.__file__).parent / 'harness.mjs').read_text(encoding='utf-8')
    start = src.index('const SCREEN = ')
    end = src.index('function redrawn')
    line = ('Still checking: the runner has some GitHub-issue settings, and I am looking at what they ' * 2)[:85].rstrip()
    js = src[start:end].replace('export ', '') + (
        f"const p = {json.dumps(chr(10).join([line] * 4))};"
        "const parts = ['top\\n', {kind: 'you', text: p}, {kind: 'say', text: 'the answer'}];"
        "console.log(JSON.stringify([screenOf(parts, 60), screenOf(parts, 160), screenOf(parts, 90)]));")
    run = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
    narrow, wide, near = json.loads(run.stdout)
    band = lambda s: [r[len('\x1b[48;5;237m'):-len('\x1b[0m')].strip() for r in s.split('\n') if r.startswith('\x1b[48;5;237m')]
    check(len(band(narrow)) > 4, 'at 60 columns the lines wrap', band(narrow))
    rows = band(wide)
    eq(len(rows), 4, 'at 160 columns each pasted line is one row')
    check(all(len(r.split()) > 1 for r in rows), 'no one-word rows', rows)
    check(wide.startswith('top\n') and '● the answer' in wide, 'plain output and the answer stay', wide)
    eq(band(near), rows, 'at 90 columns, just wider than the pasted lines, no line spills a word')


def test_redraw_tally(env: Env):
    """B959: a tally line then a kept reply redraw on separate lines, the reply's bullet not on the tally."""
    src = (Path(SLOTS.__file__).parent / 'harness.mjs').read_text(encoding='utf-8')
    js = src[src.index('const SCREEN = '):src.index('function redrawn')].replace('export ', '') + (
        "const parts = ['\\r\\x1b[2K\\x1b[2mRan 10 shell commands\\x1b[0m', {kind: 'say', text: 'No.'}];"
        "console.log(JSON.stringify(screenOf(parts, 100)));")
    run = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=30)
    out = json.loads(run.stdout)
    check('\x1b[0m\n' in out and '● No.' in out.split('\n', 1)[1], 'the reply starts its own line', out)


def main() -> int:
    node = shutil.which('node')
    if not node:
        print('  skip: no node on PATH (all but the brief check)')
    with tempfile.TemporaryDirectory() as tmp:
        env = Env(Path(tmp))
        try:
            if not node:  # F132: the brief check runs no session, so needs no node
                return report([lambda: test_brief(env), lambda: test_no_pi(env)])
            return report([lambda: test_routing(env), lambda: test_finish(env),
                           lambda: test_finish_refused(env), lambda: test_ask(env),
                           lambda: test_fence(env), lambda: test_fallback(env), lambda: test_budget(env), lambda: test_context_warn(env), lambda: test_resume(env),
                           lambda: test_tell(env), lambda: test_chat_echo(env), lambda: test_tool_tally(env), lambda: test_tally_calls(env), lambda: test_said_lines(env), lambda: test_reply_lines(env), lambda: test_redraw_rewraps(env), lambda: test_redraw_tally(env), lambda: test_enterprise(Path(tmp)), lambda: test_brief(env), lambda: test_no_pi(env)])
        finally:
            git(env.repo, 'worktree', 'remove', '--force', str(env.wt))


if __name__ == '__main__':
    sys.exit(main())
