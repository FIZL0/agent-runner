"""F890a: ACP sessions (Agent Client Protocol): a session on an agent CLI that speaks ACP on stdio, Copilot's
first (`copilot --acp`), in place of the harness loop for that provider. Behind `[run] acp = true`.

`python3 -m agent_runner.acp ...` is the client: it starts the agent in the task's worktree, sends the brief as
the first prompt and each line on its own stdin (a tell typed into its terminal, `plan tell`) as the next one,
answers `session/request_permission` with the git fence (`run fence`, tools.fence's rules: no git push, no commit
in the main checkout), and refuses every API-key auth method, so only the provider's plan login is used. Its
transcript is <notes>/harness-sessions/<sid>.jsonl in Claude Code's shape (what status, spend and resume read),
and <notes>/acp-sessions/<sid>.json keeps the agent's own session id, which `--resume` loads (`session/load`)
after a drop. `finish` and `ask` stay runner commands the agent runs in its shell; their end mark ends it.

Written in Python, not Node as the brief's acp_client.mjs: ACP is JSON-RPC over stdio, which the standard
library does, and the tests drive it without Node.
"""
from __future__ import annotations

import json
import os
import queue
import re
import shlex
import shutil
import subprocess as sp
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

try:
    from agent_runner import acp_usage
except ImportError:  # run as a script: agent_runner/ itself is on the path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from agent_runner import acp_usage
PROVIDERS = {'copilot': ['copilot', '--acp'],  # provider -> the agent's ACP command; its model goes on as --model
             'codex': ['codex-acp'],
             'antigravity': ['agy', 'acp']}  # F890e: agent_runner/acp_agy.py builds agy's (Google login only)  # F890d: agent_runner/acp_codex.py builds codex's (installed on demand)
APIKEY = re.compile(r'api[\s_-]?key|byok', re.I)
FENCE_KINDS = {'execute': 'Bash', 'edit': 'Write', 'delete': 'Write', 'move': 'Write'}
PROTOCOL = 1


def provider_of(model: str) -> str:
    return (model or '').partition(':')[0] if ':' in (model or '') else ''


def on_acp(model: str, run: dict, providers: dict | None = None) -> bool:
    """A session on `model` runs through ACP: `[run] acp` is on and its provider has an ACP agent here
    (F890f: ollama and [models.providers] on opencode acp)."""
    if run.get('acp_claude'):  # F890h: claude roles on claude-agent-acp (agent_runner/acp_claude.py)
        from agent_runner import acp_claude
        if acp_claude.is_claude(model):
            return True
    if not run.get('acp'):
        return False
    from agent_runner import acp_opencode
    return provider_of(model) in PROVIDERS or acp_opencode.serves(provider_of(model), providers)


def api_key_method(m: dict) -> bool:
    """An auth method that signs in with an API key or token, not the provider's plan login."""
    return bool(APIKEY.search(' '.join(str(m.get(k) or '') for k in ('id', 'name', 'description'))))


def plan_methods(methods: list) -> list:
    return [m for m in methods or [] if isinstance(m, dict) and not api_key_method(m)]


def agent_env(env: dict | None = None) -> dict:
    """The agent's environment, with no API key in it: only a plan login signs it in."""
    return {k: v for k, v in (env if env is not None else os.environ).items() if not k.upper().endswith('_API_KEY')}


def fence_input(tool_call: dict) -> tuple[str, dict] | None:
    """The tool call a permission request is about, as the git fence reads it (Claude Code's names);
    None for one the fence does not look at (a read, a fetch)."""
    kind = str(tool_call.get('kind') or '')
    raw = tool_call.get('rawInput') if isinstance(tool_call.get('rawInput'), dict) else {}
    if kind == 'execute' or 'command' in raw or 'cmd' in raw:
        cmd = raw.get('command') or raw.get('cmd') or tool_call.get('title') or ''
        if isinstance(cmd, list):
            cmd = shlex.join(map(str, cmd))
        return 'Bash', {'command': str(cmd)}
    if kind in FENCE_KINDS:
        path = raw.get('path') or raw.get('file_path') or raw.get('fileName') or next(
            (loc.get('path') for loc in tool_call.get('locations') or [] if isinstance(loc, dict)), '')
        return FENCE_KINDS[kind], {'file_path': str(path or '')}
    return None


def ask_fence(fence: list | None, tool_call: dict, cwd: str) -> str:
    """Why the git fence denies `tool_call`, or '' when it lets it by. A fence that cannot run denies."""
    got = fence_input(tool_call)
    if not fence or not got:
        return ''
    tool, inp = got
    try:
        r = sp.run(fence, cwd=cwd, input=json.dumps({'tool_name': tool, 'tool_input': inp, 'cwd': cwd}),
                   capture_output=True, text=True, timeout=60)
    except (OSError, sp.SubprocessError) as e:
        return f'the git fence could not run ({e}), so this call is denied'
    if r.returncode != 0:
        return f'the git fence could not run (exit code {r.returncode}), so this call is denied'
    try:
        out = json.loads((r.stdout.strip().splitlines() or ['{}'])[-1]).get('hookSpecificOutput') or {}
    except (ValueError, AttributeError):
        return 'the git fence gave an answer it cannot read, so this call is denied'
    return (out.get('permissionDecisionReason') or 'the git fence denies it') \
        if out.get('permissionDecision') == 'deny' else ''


def pick_option(options: list, allow: bool) -> str:
    """The optionId answering a permission request: a one-time allow or reject (never 'always', so every
    call is fenced)."""
    want = ('allow_once',) if allow else ('reject_once', 'reject_always')
    for k in want:
        for o in options or []:
            if o.get('kind') == k:
                return o.get('optionId', '')
    return ''


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


class Transcript:
    """<notes>/harness-sessions/<sid>.jsonl, one entry a line in Claude Code's shape."""

    def __init__(self, notes: Path, sid: str, cwd: str, model: str):
        self.file = Path(notes) / 'harness-sessions' / f'{sid}.jsonl'
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.sid, self.cwd, self.model = sid, cwd, model
        self.parent = None

    def write(self, typ: str, message: dict, **extra) -> None:
        u = str(uuid.uuid4())
        e = {'type': typ, 'uuid': u, 'parentUuid': self.parent, 'sessionId': self.sid, 'cwd': self.cwd,
             'timestamp': now(), 'message': message, **extra}
        self.parent = u
        with self.file.open('a', encoding='utf-8') as f:
            f.write(json.dumps(e) + '\n')

    def user(self, text: str) -> None:
        self.write('user', {'role': 'user', 'content': [{'type': 'text', 'text': text}]})

    def assistant(self, content: list, usage: dict | None = None, stop: str | None = 'end_turn') -> None:
        self.write('assistant', {'id': f'msg_{uuid.uuid4().hex}', 'type': 'message', 'role': 'assistant',
                                 'model': self.model, 'content': content, 'stop_reason': stop,
                                 'usage': usage or {'input_tokens': 0, 'output_tokens': 0}})

    def tool_result(self, call_id: str, text: str, is_error: bool = False) -> None:
        self.write('user', {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': call_id,
                                                         'content': text, 'is_error': is_error}]})

    def note(self, text: str) -> None:
        self.write('system', {'role': 'system', 'content': text}, subtype='acp')


def claude_usage(u: dict | None) -> dict:
    """An ACP usage object (camelCase or snake_case) in Claude's names."""
    u = u or {}
    g = lambda *ks: int(next((u[k] for k in ks if isinstance(u.get(k), (int, float))), 0))
    return {'input_tokens': g('inputTokens', 'input_tokens'), 'output_tokens': g('outputTokens', 'output_tokens'),
            'cache_read_input_tokens': g('cachedReadTokens', 'cacheReadTokens', 'cache_read_input_tokens'),
            'cache_creation_input_tokens': g('cachedWriteTokens', 'cacheWriteTokens', 'cache_creation_input_tokens')}


class Client:
    """One ACP agent process and the JSON-RPC talk with it."""

    def __init__(self, argv: list[str], cwd: str, fence: list | None, transcript: Transcript, env: dict | None = None):
        self.cwd, self.fence, self.t = cwd, fence, transcript
        self.p = sp.Popen(argv, cwd=cwd, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sys.stderr, text=True,
                          env=agent_env(env), bufsize=1)
        self.next_id = 0
        self.replies: dict[int, queue.Queue] = {}
        self.lock = threading.Lock()
        self.loading = False  # session/load replays the old talk as updates: not written again
        self.text: list[str] = []
        self.content: list[dict] = []
        self.usage: dict = {}
        self.denied: list[str] = []
        self.last = time.time()  # F890b: when the agent last said anything
        self.quiet = acp_usage.QUIET
        threading.Thread(target=self.read, daemon=True).start()

    def send(self, msg: dict) -> None:
        with self.lock:
            self.p.stdin.write(json.dumps({'jsonrpc': '2.0', **msg}) + '\n')
            self.p.stdin.flush()

    def call(self, method: str, params: dict, timeout: float | None = None) -> dict:
        """The result of `method`; RuntimeError on an error reply or the agent's end."""
        with self.lock:
            self.next_id += 1
            i = self.next_id
        q = self.replies[i] = queue.Queue()
        self.send({'id': i, 'method': method, 'params': params})
        try:
            r = q.get(timeout=timeout) if timeout is not None else acp_usage.wait_reply(q, lambda: self.last, self.quiet)
        except queue.Empty:
            raise RuntimeError(f'{method}: no answer in {timeout} s') from None
        if r is None:
            raise RuntimeError(f'{method}: the agent ended (exit {self.p.poll()})')
        if 'error' in r:
            raise RuntimeError(f"{method}: {r['error'].get('message', r['error'])}")
        return r.get('result') or {}

    def read(self) -> None:
        for line in self.p.stdout:
            self.last = time.time()
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if not isinstance(m, dict):
                continue
            if 'method' in m and 'id' in m:
                threading.Thread(target=self.answer, args=(m,), daemon=True).start()
            elif 'method' in m:
                if m['method'] == 'session/update':
                    self.update((m.get('params') or {}).get('update') or {})
            elif m.get('id') in self.replies:
                self.replies.pop(m['id']).put(m)
        for q in list(self.replies.values()):
            q.put(None)

    def answer(self, m: dict) -> None:
        """A request of the agent's: a permission goes to the git fence; nothing else is offered."""
        if m['method'] != 'session/request_permission':
            self.send({'id': m['id'], 'error': {'code': -32601, 'message': f"{m['method']} is not offered"}})
            return
        p = m.get('params') or {}
        call = p.get('toolCall') or {}
        why = ask_fence(self.fence, call, self.cwd)
        if why:
            self.denied.append(why)
            self.t.note(f'git fence denied {call.get("title") or call.get("kind")}: {why}')
            print(f'\n[git fence] denied: {why}', flush=True)
        opt = pick_option(p.get('options') or [], not why)
        outcome = {'outcome': 'selected', 'optionId': opt} if opt else {'outcome': 'cancelled'}
        self.send({'id': m['id'], 'result': {'outcome': outcome}})

    def flush_text(self) -> None:
        if self.text:
            self.content.append({'type': 'text', 'text': ''.join(self.text)})
            self.text = []

    def update(self, u: dict) -> None:
        if self.loading:
            return
        kind = u.get('sessionUpdate')
        if kind == 'agent_message_chunk':
            c = u.get('content') or {}
            if c.get('type') == 'text':
                self.text.append(c.get('text', ''))
                print(c.get('text', ''), end='', flush=True)
        elif kind == 'tool_call':
            self.flush_text()
            self.content.append({'type': 'tool_use', 'id': u.get('toolCallId', ''), 'name': u.get('kind') or 'tool',
                                 'input': u.get('rawInput') if isinstance(u.get('rawInput'), dict)
                                 else {'title': u.get('title', '')}})
            print(f"\n● {u.get('title') or u.get('kind')}", flush=True)
        elif kind == 'tool_call_update' and u.get('status') in ('completed', 'failed'):
            self.end_message(stop='tool_use')
            out = ''.join(str((b.get('content') or {}).get('text', '')) for b in u.get('content') or []
                          if isinstance(b, dict))
            self.t.tool_result(u.get('toolCallId', ''), out, u.get('status') == 'failed')
        elif kind == 'usage_update' and isinstance(u.get('usage'), dict):
            self.usage = u['usage']

    def end_message(self, stop: str | None = 'end_turn', usage: dict | None = None) -> None:
        self.flush_text()
        if self.content or usage:
            self.t.assistant(self.content or [{'type': 'text', 'text': ''}], claude_usage(usage), stop)
        self.content = []

    def close(self) -> None:
        try:
            self.p.stdin.close()
        except OSError:
            pass
        try:
            self.p.wait(10)
        except sp.TimeoutExpired:
            self.p.kill()


def session_file(notes: Path, sid: str) -> Path:
    return Path(notes) / 'acp-sessions' / f'{sid}.json'


def start(c: Client, notes: Path, sid: str, cwd: str, resume: bool) -> str:
    """Initialize, refuse API-key sign-in, and open (or load) the session; the agent's session id."""
    init = c.call('initialize', {'protocolVersion': PROTOCOL, 'clientCapabilities': {
        'fs': {'readTextFile': False, 'writeTextFile': False}, 'terminal': False}}, timeout=120)
    keyed = [m.get('id') for m in init.get('authMethods') or [] if isinstance(m, dict) and api_key_method(m)]
    if keyed:
        c.t.note(f'API-key sign-in refused: {", ".join(map(str, keyed))}')
    sf = session_file(notes, sid)
    if resume:
        try:
            agent_sid = json.loads(sf.read_text(encoding='utf-8'))['agentSessionId']
        except (OSError, ValueError, KeyError):
            raise RuntimeError(f'acp: session {sid} has no saved agent session ({sf})') from None
        if not (init.get('agentCapabilities') or {}).get('loadSession'):
            raise RuntimeError('acp: the agent cannot load a session (no loadSession)')
        c.loading = True
        try:
            c.call('session/load', {'sessionId': agent_sid, 'cwd': cwd, 'mcpServers': []}, timeout=300)
        finally:
            c.loading = False
        return agent_sid
    try:
        r = c.call('session/new', {'cwd': cwd, 'mcpServers': []}, timeout=300)
    except RuntimeError as e:
        if 'auth' in str(e).lower():
            ok = plan_methods(init.get('authMethods'))
            raise RuntimeError(f'acp: the agent is not signed in ({e}); sign in with its plan login '
                               f'({", ".join(str(m.get("name") or m.get("id")) for m in ok) or "none offered"}), '
                               'never an API key') from None
        raise
    agent_sid = r['sessionId']
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(json.dumps({'agentSessionId': agent_sid, 'cwd': cwd}), encoding='utf-8')
    return agent_sid


def prompt(c: Client, agent_sid: str, text: str, retell: int = 5) -> str:
    """One turn, and after a turn in which the git fence denied a call (an agent such as Copilot ends the turn
    as cancelled then), a next turn telling it why, at most `retell` times: the stop reason."""
    c.t.user(text)
    r = c.call('session/prompt', {'sessionId': agent_sid, 'prompt': [{'type': 'text', 'text': text}]})
    c.end_message(usage=r.get('usage') or c.usage or None)
    c.usage = {}
    print(flush=True)
    if c.denied and retell > 0:
        why = '\n'.join(f'- {w}' for w in c.denied)
        c.denied = []
        return prompt(c, agent_sid, f'The git fence denied a tool call:\n{why}\nGo on with the task without it.',
                      retell - 1)
    return str(r.get('stopReason') or '')


def ended(notes: Path) -> bool:
    """`run finish` or `run ask` left this slot's end mark (tools.end_mark)."""
    slot = os.environ.get('AGENT_RUNNER_SLOT')
    return bool(slot and (Path(notes) / f'slot{slot}.end').exists())


def tells(stream) -> queue.Queue:
    """Each non-blank line of `stream` (the session's terminal), queued; None once it closes."""
    q: queue.Queue = queue.Queue()

    def read():
        for line in stream:
            if line.strip():
                q.put(line.strip())
        q.put(None)
    threading.Thread(target=read, daemon=True).start()
    return q


def parse(argv: list[str]) -> dict:
    a = {'idle': 300, 'once': False, 'resume': False, 'fence': None, 'agent': None, 'model': '', 'notes': '.',
         'sid': '', 'prompt_file': '', 'system_file': '', 'quiet': None, 'providers': {}}
    it = iter(argv)
    for k in it:
        v = lambda: next(it)
        if k in ('--session-id', '--resume'):
            a['sid'], a['resume'] = v(), k == '--resume'
        elif k == '--model':
            a['model'] = v()
        elif k == '--notes':
            a['notes'] = v()
        elif k == '--fence-cmd':
            a['fence'] = json.loads(v())
        elif k == '--agent-cmd':
            a['agent'] = json.loads(v())
        elif k == '--prompt-file':
            a['prompt_file'] = v()
        elif k == '--system-file':
            a['system_file'] = v()
        elif k == '--idle':
            a['idle'] = float(v())
        elif k == '--quiet':  # F890b: s a turn may go with no word from the agent
            a['quiet'] = float(v())
        elif k == '--once':
            a['once'] = True
        elif k == '--providers':  # F890f: [models.providers], for opencode acp
            a['providers'] = json.loads(v())
    return a


def agent_argv(model: str) -> list[str]:
    provider, _, name = model.partition(':')
    from agent_runner import acp_claude
    if acp_claude.is_claude(model):  # F890h
        return acp_claude.argv(model)
    if provider == 'codex':  # F890d
        from agent_runner import acp_codex
        return acp_codex.argv(name)
    if provider == 'antigravity':  # F890e
        from agent_runner import acp_agy
        return acp_agy.argv(name)
    base = list(PROVIDERS[provider])
    base[0] = shutil.which(base[0]) or base[0]
    return base + (['--model', name] if name else [])


def main(argv: list[str] | None = None, stdin=None) -> int:
    a = parse(sys.argv[1:] if argv is None else argv)
    cwd = os.getcwd()
    notes = Path(a['notes'])
    t = Transcript(notes, a['sid'], cwd, a['model'])
    if provider_of(a['model']) == 'codex':  # F890d: a ChatGPT login only, checked before any install or start
        from agent_runner import acp_codex
        if why := acp_codex.refusal():
            print(why, file=sys.stderr)
            t.note(why)
            return 1
    env = None
    if provider_of(a['model']) == 'antigravity':  # F890e: the Google login only
        from agent_runner import acp_agy
        if why := acp_agy.refusal():
            print(why, file=sys.stderr)
            t.note(why)
            return 1
        env = acp_agy.env()
    from agent_runner import acp_claude
    if acp_claude.is_claude(a['model']):  # F890h: the Claude plan login only
        if why := acp_claude.refusal():
            print(why, file=sys.stderr)
            t.note(why)
            return 1
        env = acp_claude.env(a['model'])
    agent = a['agent']
    from agent_runner import acp_opencode
    if provider_of(a['model']) not in PROVIDERS and acp_opencode.serves(provider_of(a['model']), a['providers']):
        provider, _, name = a['model'].partition(':')  # F890f: local and own-provider models on opencode acp
        if why := acp_opencode.refusal(provider, a['providers']):
            print(why, file=sys.stderr)
            t.note(why)
            return 1
        env = acp_opencode.env(provider, name, a['providers'])
        agent = agent or acp_opencode.argv()
    c = Client(agent or agent_argv(a['model']), cwd, a['fence'], t, env=env)
    if a['quiet']:
        c.quiet = a['quiet']
    q = tells(stdin or sys.stdin)
    try:
        agent_sid = start(c, notes, a['sid'], cwd, a['resume'])
        if acp_claude.is_claude(a['model']):  # F890h: every tool call asks, so the fence answers it
            acp_claude.ask_mode(c, agent_sid)
        if not a['resume']:
            first = '\n\n'.join(Path(f).read_text(encoding='utf-8') for f in (a['system_file'], a['prompt_file'])
                                if f and Path(f).exists())
            prompt(c, agent_sid, first or 'Go on.')
        elif q.empty():
            prompt(c, agent_sid, 'The session was cut off; go on with the task where you left it.')
        if a['once']:
            return 0
        while not ended(notes):
            try:
                tell = q.get(timeout=a['idle'])
            except queue.Empty:
                t.note(f'idle {a["idle"]:g} s with nothing told: the session ends')
                return 0
            if tell is None:
                return 0
            prompt(c, agent_sid, tell)
        return 0
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        t.note(str(e))
        if cap := acp_usage.quota_text(str(e)):  # F890b: the reap holds the provider or falls back
            acp_usage.write_cap(t, cap)
        return 1
    finally:
        c.close()


# --- the backend slots.backend_for picks ----------------------------------------------------------------------

def backend():
    """The slots backend for an ACP session: the harness's, with this client in its place."""
    from agent_runner import slots

    class Acp(slots.Harness):
        def flags(self, sid, model, idle, resume, once, artifact=False):
            if resume and not slots.C.notes('acp-sessions').joinpath(f'{sid}.json').exists():
                raise FileNotFoundError(f'acp session {sid} is missing')
            flags = ['--resume' if resume else '--session-id', sid, '--model', model,
                     '--notes', str(slots.C.notes()), '--fence-cmd', json.dumps(slots.fence_argv())]
            if getattr(slots.C, 'providers', None):  # F890f
                flags += ['--providers', json.dumps(slots.C.providers)]
            flags += ['--once'] if once else ['--idle', str(idle)]
            if (brief := slots.C.notes(f'{sid}.brief')).exists():
                flags += ['--system-file', str(brief)]
            return flags

        def argv(self, prompt, pf, sid, flags):
            return [sys.executable, str(Path(__file__).resolve()), *flags, '--prompt-file', str(pf)]

    return Acp()


if __name__ == '__main__':
    sys.exit(main())
