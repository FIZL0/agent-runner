"""B809b: what explains a control session's question, kept with it when the run files it under Needs you
(`control.file_control_ask`): the text of the message it ended, the pictures that names, the session's name and project.

It is kept in the item's ask file (`asks.keep_explained`; `need_detail` reads it). `fill` does so once for the items an
older run filed without it.

Not one of the FAMILY modules `share` reaches, so the run's settings are read through `state` at call time."""

from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import unquote

from agent_runner import asks, control_settled, need_detail, plan as P, state as S
from agent_runner.plan_question import cut_question, decide_question, on_a_line

TEXT_MAX = 12_000  # characters: below need_detail.FILE_MAX in any script
TYPES = '|'.join(re.escape(x) for x in need_detail.SHOT_TYPES)
PICTURE = re.compile(rf'\[(?P<alt>[^\]\n]*)\]\(<?(?P<md>[^)>\n]+?(?:{TYPES}))>?(?:\s+"[^"\n]*")?\)'  # ![alt](path)
                     rf'|`(?P<code>[^`\n]+?(?:{TYPES}))`'
                     rf'|(?<![^\s("\'*<\[])(?P<bare>[^\s`()\[\]<>"\'*]+?(?:{TYPES}))(?![\w/])', re.I)
# the question as `control.file_control_ask` words it in the task, and the session
FILED = re.compile(r'\*\* \([^)]*\) Control session (\d+) asked the person: "(.*?)" Carry on from their answer ')
RESUME = re.compile(r'--resume ([0-9a-f]{8}-[0-9a-f-]{27})\b')
FILLED: set[str] = set()  # the plans this process has looked through (`fill`)


def _above(text: str) -> str:
    """`text` without its DECIDE line, if it ends on one; '' when no words are left."""
    text = text.strip()
    if decide_question(text):
        text = '\n'.join(text.splitlines()[:-1]).rstrip()
    return text if re.search(r'\w', text) else ''


def explained(rows: list, q: str) -> tuple[str, str]:
    """(the text that explains question `q` in transcript entries `rows`, the folder its session worked in): what the
    message that ended on `q` says above its DECIDE line, else the message shown before it. ('', '') without `q`."""
    from agent_runner.control import message_text
    said = [(d, t) for d in rows if isinstance(d, dict) and d.get('type') == 'assistant' and not d.get('isSidechain')
            and not d.get('isApiErrorMessage') and (d.get('message') or {}).get('model') != '<synthetic>'
            and (t := message_text(d).strip())]
    q = on_a_line(q)  # B840: one filed before may hold its marks, and be cut

    def asks_q(t: str) -> bool:
        asked = decide_question(t)
        return bool(asked) and q in (asked, cut_question(asked))
    at = next((i for i in range(len(said) - 1, -1, -1) if asks_q(said[i][1])), -1)
    for d, t in reversed(said[:at + 1]):
        if text := _above(t):
            return text, str(d.get('cwd') or '')
    return '', ''


def _inside(f: Path, sid: str) -> bool:
    """Whether the real path `f` is in this project, or in the scratchpad Claude Code gave session `sid`."""
    if f.is_relative_to(os.path.realpath(S.ROOT)):
        return True
    from agent_runner.slots import tmp_roots
    if not any(f.is_relative_to(os.path.realpath(r)) for r in (*tmp_roots(), Path.home() / '.cache')):
        return False
    parts = f.parts
    return bool(sid) and any(parts[i] == sid and parts[i + 1] == 'scratchpad' and re.fullmatch(r'claude(-\w+)?', parts[i - 2])
                             for i in range(2, len(parts) - 2))


def pictures(text: str, sid: str, cwd: str = '') -> list[tuple[bytes, str, str]]:
    """(its bytes, its suffix, its caption) of each local picture `text` names, in this project or session `sid`'s
    scratchpad and of a type Needs you shows. A relative path is from `cwd`, else from the project."""
    out: list[tuple[bytes, str, str]] = []
    seen: set[str] = set()
    for m in PICTURE.finditer(text):
        name = (m['md'] or m['code'] or m['bare']).strip()
        name = unquote(name[7:]) if name.lower().startswith('file://') else unquote(name) if m['md'] else name
        if '://' in name or '\0' in name or len(out) >= need_detail.SHOTS_MAX:
            continue
        name = os.path.expanduser(name)
        for base in dict.fromkeys((cwd or str(S.ROOT), str(S.ROOT))):
            try:
                f = Path(os.path.realpath(os.path.join(base, name)))
                if str(f) in seen or not f.is_file() or not _inside(f, sid):
                    continue
                if f.suffix.lower() not in need_detail.SHOT_TYPES or f.stat().st_size > need_detail.SHOT_MAX:
                    continue
                data = f.read_bytes()
            except (OSError, ValueError):
                continue
            if need_detail.image_type(data[:16]):
                seen.add(str(f))
                out.append((data, f.suffix.lower(), ' '.join((m['alt'] or f.stem).split())[:200]))
                break
    return out


def session_name(n: int, title: str) -> str:
    """Control session `n`'s name, without its project and number, from the `title` it goes by; '' for none."""
    words = title.strip()
    for lead in (S.ROOT.name, str(n)):
        words = '' if words == lead else words.removeprefix(f'{lead} · ')
    return '' if words == f'control {n}' else words


def keep(tid: str, sid: str, q: str, rows: list, n: int, title: str) -> bool:
    """Keep what explains question `q` of session `sid` as item `tid`'s. Whether there was a text."""
    text, cwd = explained(rows, q)
    if len(text) > TEXT_MAX:
        text = text[:TEXT_MAX].rsplit(None, 1)[0] + ' …'
    asks.keep_explained(tid, {'text': text, 'session': session_name(n, title), 'project': S.ROOT.name},
                        pictures(text, sid, cwd))
    return bool(text)


def filed(tid: str, sid: str, q: str, rows: list, n: int) -> None:
    """The run filed question `q` of control session `n` as `tid`. Never stops the filing."""
    try:
        from agent_runner import control as K
        from agent_runner.control_misc import person_name
        title = K.control_state(rows)['title']
        keep(tid, sid, q, rows, n, person_name(n, title) or title or K.control_given(n))
    except Exception as e:  # noqa: BLE001
        S.log(f'{tid}: what explains its question was not kept: {e}')


def _sid(text: str, tid: str) -> str:
    """The session that asked what item `tid` (its task's `text`) asks; '' when nothing says."""
    if m := RESUME.search(text):
        return m[1]
    for f in control_settled.folder(S.C).glob('*.filed'):
        if tid in control_settled.read_json(f, {}).get('ids', []):
            return f.stem
    return ''


def _fill(tid: str) -> bool:
    """`fill` one waiting DECIDE, `tid`."""
    from agent_runner import control as K
    text = ' '.join(x.strip() for x in P.section(S.C.todo, tid))
    m = FILED.search(text)
    if not m or ' — your answer (' in text or need_detail.asks_file(tid).get('text'):
        return False
    n, q = int(m[1]), m[2]
    task, _, block = text.rpartition(' BLOCKED: ')
    if not re.match(rf'(?:shelved: )?DECIDE: {re.escape(q)}(?=\s|$)', block):
        return False
    sid = _sid(task, tid)
    if not sid or not K.transcript(sid):
        return False
    rows = list(K.entries(sid, skip_bad=True))
    return bool(explained(rows, q)[0]) and keep(tid, sid, q, rows, n, K.control_state(rows)['title'])


def fill() -> list[str]:
    """Once a process: give each control session's question that waits with no text its own, from the session's
    transcript, when that is still there. An item answered since, or that asks something else by now, is left alone."""
    try:
        file_strays()  # B1338: called on every look (close_controls), throttled by itself
    except (Exception, SystemExit) as e:  # noqa: BLE001 - never stops the run
        S.log(f'stored questions could not be filed under Needs you: {e}')
    if str(S.C.todo) in FILLED:
        return []
    try:
        waits = [a[1] for a in P.asks(S.C.todo, all=True) if a[0] == 'DECIDE']
    except (OSError, SystemExit):
        return []  # the next look tries again
    FILLED.add(str(S.C.todo))
    out = []
    for tid in waits:
        try:
            if _fill(tid):
                out.append(tid)
        except (Exception, SystemExit) as e:  # noqa: BLE001 - one item never stops the run or the others
            S.log(f'{tid}: what explains its question could not be filled in: {e}')
    if out:
        S.log(f'{", ".join(out)}: what explains the question was filled in from its session')
    return out


# --- F880: a question the chat asked but never stored still gets its card; `plan ask --host` asks on another machine --

MISSED: set[str] = set()  # the questions this process has logged as missed (each once)
QUESTION_END = re.compile(r'((?:[^.!?\n]|[.!?](?!\s))*\?)[\s*_`)"\']*$')  # the last sentence of a message, when it asks


def yes_no(q: str) -> bool:
    """Whether question `q` (with no DECIDE line) is answered by Yes or No: not a which/what/how question, nor a choice
    of two ('… or …?'), whose buttons would not answer it."""
    return not re.match(r"(?i)(?:\W*)(?:which|what|how|why|where|when|who)\b", q) and not re.search(r'(?i)\bor\b', q)


def missed_question(text: str) -> str:
    """The question a chat's last message `text` asks with no stored `plan ask`, as a DECIDE line's words with its
    options: its DECIDE line (Yes / No added when it has no bracket of options), else the question it ends on
    (Yes / No). '' when it asks nothing."""
    from agent_runner.plan_question import OPTIONS_END
    q = decide_question(text)
    if not q:
        lines = [x for x in text.strip().splitlines() if x.strip()]
        m = QUESTION_END.search(lines[-1].strip()) if lines else None
        q = ' '.join(m[1].strip(' *_`>-').split()) if m else ''
        if not re.search(r'\w', q) or not yes_no(q):
            return ''
    if OPTIONS_END.search(q):
        return q
    if not yes_no(q):
        return ''  # Yes / No would not answer it: Needs you still lists it with no buttons (`ask_of`'s bare)
    links = re.search(r'(?:\s+https?://\S+)+\s*$', q)
    head, tail = (q[:links.start()], links[0].strip()) if links else (q, '')
    return f'{head.rstrip()} [Yes / No]' + (f' {tail}' if tail else '')


def missed_ask(text: str, uuid: str = '', bare: bool = False) -> list[dict]:
    """F880: the card of the question `text` (a chat's last message) asks when no `plan ask` stored it: [ask] or [].
    The miss is logged, once per question."""
    from agent_runner.chat_question import ask_of
    q = missed_question(text)
    a = ask_of(f'DECIDE: {q}', uuid, bare) if q else None
    if not a:
        return []
    if a['id'] not in MISSED:
        MISSED.add(a['id'])
        try:
            S.log(f'a chat asked "{cut_question(q, 120)}" with no stored question (plan ask): its card was made from its words')
        except Exception:  # noqa: BLE001 - no run state: the card alone
            pass
    return [a]


def host_target(name: str) -> tuple[str, str]:
    """(ssh host, project folder there) for `plan ask --host NAME`: a project the hosts list knows by that name, else
    NAME is the ssh host itself (folder '')."""
    from agent_runner import project_hosts
    try:
        v = project_hosts.load().get(name) or {}
    except Exception:  # noqa: BLE001
        v = {}
    return (str(v['ssh']), str(v.get('path') or '')) if v.get('ssh') else (name, '')


def remote_ask(argv: list[str], run=None) -> int:
    """F880: `plan ask … --host NAME [--project DIR]`: store the question in that machine's runner, over ssh, so a
    chat for another project asks it there. `run(host, script)` returns its output (tests); exit as the remote's."""
    import shlex
    import subprocess
    import sys
    argv = list(argv)
    k = argv.index('--host')
    if k + 1 >= len(argv):
        print('plan ask: --host needs a NAME (a project in `hosts`, or an ssh host with --project DIR)', file=sys.stderr)
        return 2
    host, folder = host_target(argv[k + 1])
    del argv[k:k + 2]
    if '--project' in argv and (j := argv.index('--project')) + 1 < len(argv):
        folder = argv[j + 1]
        del argv[j:j + 2]
    if not folder:
        print(f'plan ask: --host {host}: no project known by that name; add --project DIR (its folder there)', file=sys.stderr)
        return 2
    words = ' '.join(shlex.quote(a) for a in ['plan', 'ask', *argv])
    script = (f'cd {shlex.quote(folder) if not folder.startswith("~/") else "~/" + shlex.quote(folder[2:])} && '
              f'if [ -x ./run ]; then ./run {words}; else agent-runner {words}; fi')
    if run:
        return run(host, script)
    r = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', host, script],
                       capture_output=True, text=True, timeout=120)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode == 0:
        print(f'(stored on {host}, in {folder})')
    return r.returncode


# --- B1338: a question stored with `plan ask` that no chat of this project files still gets its Needs you item ---------

STRAY_GRACE = 600  # s: a question this project's own chat stored is filed by that chat's turn end well before this
STRAY_MAX_AGE = 7 * 86400  # s: an older stored question is left alone (not a flood of old ones on the first look)
STRAY_EVERY = 60  # s between looks


def _open_questions() -> set[str]:
    """The loose wording of each DECIDE waiting in this project's plan, shelved ones too."""
    from agent_runner import option_tasks as O
    return {O._loose(a[3]) for a in P.asks(S.C.todo, all=True) if a[0] == 'DECIDE'}


def strays(now: float | None = None) -> list[tuple[Path, str]]:
    """(its file, its DECIDE words with options) of each question stored here with no item yet, none waiting that
    asks it, not answered or queued, older than STRAY_GRACE: one asked from another project's chat
    (`plan ask --project`), whose own turn end files nothing here."""
    import json
    import time
    from agent_runner import option_tasks as O
    now = time.time() if now is None else now
    d = O._dir()
    if not d.is_dir():
        return []
    have, answered, out = _open_questions(), O._answered(), []
    for p in sorted(d.glob('*.json')):
        try:
            data, age = json.loads(p.read_text(encoding='utf-8')), now - p.stat().st_mtime
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or data.get('item') or data.get('queued') or O._claimed(p):
            continue
        q, opts = str(data.get('question') or '').strip(), list(data.get('options') or {})
        if not q or not opts or not STRAY_GRACE <= age <= STRAY_MAX_AGE:
            continue
        if O._key(q) in answered or O._loose(q) in have:
            continue
        if not re.search(r'\[[^\]]*\]\s*$', q):
            q = f'{q} [{" / ".join(opts)}]'
        out.append((p, q))
    return out


STRAY_AT = [0.0]


def file_strays(now: float | None = None, force: bool = False) -> list[str]:
    """B1338: file each `strays` question under Needs you as a DECIDE item, committed as `control.file_control_ask`
    commits its own, and stamp the item id in its file so a tap on its option queues the stored tasks. The ids."""
    import json
    import time
    t = time.time() if now is None else now
    if not force and t - STRAY_AT[0] < STRAY_EVERY:
        return []
    STRAY_AT[0] = t
    found = strays(now)
    if not found or not S.MERGE.acquire(blocking=False):
        return []
    try:
        rel = S.plan_rel('TODO.md')
        if not S.C.plan_external and S.git('status', '--porcelain', '--', rel).stdout.strip():
            return []  # somebody mid-edit: the next look files it
        new = []
        for p, q in found:
            tid = P.add('F', f'A chat asked the person: "{q}" (stored with `plan ask` from another project\'s chat). '
                        'Its answer queues the tasks stored for that option.', todo=S.ROOT / rel, pri='normal')
            P.block(tid, f'DECIDE: {q}', todo=S.ROOT / rel, after=[])
            new.append((tid, p))
        ids = [t for t, _ in new]
        if not S.commit_plan(f'Plan: {", ".join(ids)}, a stored question asked the person', rel):
            if not S.C.plan_external:
                S.git('checkout', '-q', '--', rel)
            return []
        for tid, p in new:
            try:
                p.write_text(json.dumps({**json.loads(p.read_text(encoding='utf-8')), 'item': tid}, indent=1))
            except (OSError, ValueError):
                pass
        S.log(f'{", ".join(ids)}: a question stored with plan ask and filed by no chat here, now under Needs you')
        return ids
    finally:
        S.MERGE.release()


# --- B1345: a chat's card of a question it stored in another project (`plan ask --project`) reads that project's store -

ASKED_INTO: dict[str, Path] = {}  # the question's key -> the option-tasks folder it was stored in, when not this run's


def note_store(path) -> None:
    """Remember the option-tasks folder of question file `path` a chat's card was read from, when it is not this
    run's own (`plan ask --project` from this project's chat), so its card's counts, tap and answer look there."""
    import json
    from agent_runner import option_tasks as O
    try:
        p = Path(path).expanduser().resolve()
        own = O._dir().resolve()
        if p.parent == own:
            return
        q = json.loads(p.read_text(encoding='utf-8')).get('question') or ''
    except (OSError, ValueError, AttributeError, SystemExit):
        return
    if (k := O._key(q)):
        ASKED_INTO[k] = p.parent


def store_of(question: str) -> Path | None:
    """The other project's option-tasks folder `question` was stored in (`note_store`); None for this run's own."""
    from agent_runner import option_tasks as O
    return ASKED_INTO.get(O._key(question))


def project_of(store: Path) -> Path:
    """The project folder of option-tasks folder `store`: the folder its notes folder (`.runner`…) sits in."""
    import subprocess
    r = subprocess.run(['git', '-C', str(store), 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else store.parent.parent


def add_there(store: Path):
    """A `plan add` for `option_tasks.queue` that adds each task to the plan of the project `store` belongs to:
    the id it added, '' when refused."""
    import subprocess
    import sys

    def add(args: list[str]) -> str:
        env = {**os.environ, 'AGENT_RUNNER_REPO': str(project_of(store))}
        pkg = Path(__file__).resolve().parent.parent
        r = subprocess.run([sys.executable, '-m', 'agent_runner', 'plan', 'add', *args], capture_output=True,
                           text=True, env=env, cwd=str(pkg), timeout=120)
        m = re.search(r'\badded ([A-Z]+\d+\w*)', r.stdout)
        return m.group(1) if m else ''
    return add
