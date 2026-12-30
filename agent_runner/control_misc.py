"""C69: the small control session helpers in one module: idle closed marks (B859), the person's own names (F129),
the first message typed in once Remote Control is up (B147), and a question about another project answered after
the session closed (B785). Imported by `control` only inside functions, as `control` is imported here."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from agent_runner import control as K, plat, state  # state.C at call time: init points it at another repository
from agent_runner.control import CONTROL_LINK_WAIT, SESSION_LINK
from agent_runner.state import log

# ---- B859: control sessions closed for being idle, kept in the chat list under Quiet


def idle_closed(n: int, sid: str, at: float) -> None:
    """Mark control session `n` (conversation `sid`, last active at `at`) as closed for being idle."""
    try:
        state.C.notes(f'control{n}.closed').write_text(f'{int(at)} {sid}\n', encoding='utf-8')
    except OSError:
        pass


def idle_closed_chats(quiet: float, now: float | None = None) -> dict[int, tuple[float, str]]:
    """{N: (last active, sid)} of the control sessions closed for being idle (`idle_closed`) that are not live
    again and whose last activity is under `quiet` s ago. A read only: an old mark is left (`end_control` drops it)."""
    from agent_runner.control import control_live
    now = time.time() if now is None else now
    out = {}
    if state.C is None:  # no repository yet
        return out
    for f in state.C.notes().glob('control*.closed'):
        if not (m := re.fullmatch(r'control(\d+)\.closed', f.name)):
            continue
        n = int(m[1])
        try:
            at_s, _, sid = f.read_text(encoding='utf-8').strip().partition(' ')
            at = float(at_s)
        except (OSError, ValueError):
            continue
        if not control_live(n) and quiet > 0 and now - at < quiet and sid:
            out[n] = (at, sid.strip())
    return out


# ---- B899: a chat the model could not name (usage limit, an error, no reply) is "Chat N"

NAMING_FAILED_RE = re.compile(r"usage limit|limit reached|hit your limit|rate limit|api error|^error\b|"
                              r"overloaded|^\W*$", re.I)


def naming_failed(summary: str) -> bool:
    """B899: whether `summary`, what a chat gave `control --title`, is no name: empty, or the model's error text
    (a usage limit, an API error) instead of words saying what the chat is for."""
    return bool(NAMING_FAILED_RE.search(' '.join(str(summary or '').split())))


def numbered_name(n: int) -> str:
    """B899: the plain name of chat `n` when naming it failed: "<repo> · Chat N" (the run page shows "Chat N"),
    never a name another chat had."""
    return f'{K.run_label()} · Chat {n}'


def name_unnamed(n: int) -> str:
    """B899: give chat `n` its plain numbered name (`numbered_name`) in state, so no earlier chat's name stays on
    it. The name given."""
    name = numbered_name(n)
    K.control_give(n, name)
    return name


# ---- F129: the person's own name for a control session (control --rename)



def person_name_file(n: int) -> Path:
    """F129: `<notes>/control<n>.name`: the name the person gave control session `n` on the run page or in the TUI,
    and the custom title its transcript had then (JSON {name, was}), until the typed /rename shows there."""
    return state.C.notes(f'control{n}.name')


def person_name(n: int, title: str) -> str:
    """F129: the name the person last gave control session `n`, whose transcript's custom title is `title`; '' when
    the person named it nowhere but the apps. A title that changed since (a rename in the apps, or the typed
    one arriving) is the newer name, so the record stands only until then."""
    try:
        d = json.loads(person_name_file(n).read_text(encoding='utf-8'))
        return str(d['name']) if title in (str(d['was']), str(d['name'])) else ''
    except (OSError, ValueError, KeyError, TypeError):
        return ''


def control_rename(number: str, name: str) -> int:
    """F129 `control --rename N NAME`: the person's own rename of control session `n` (c1 too), from the run app or
    the TUI: `/rename NAME` is typed into it, so its custom title is the person's and `control_renamed` keeps it
    (never closed when idle, B41; `control --title` does not replace it). The name is kept in state too, so it
    shows at once, before the turn under way ends."""
    if not number.isdigit():
        print(f'--rename N NAME: N is the control session\'s number, not {number!r}', file=sys.stderr)
        return 2
    n, name = int(number), ' '.join(str(name or '').split())[:80]
    if not name or name.startswith('/'):
        print('--rename needs a name', file=sys.stderr)
        return 2
    if not K.control_live(n):
        print(f'control {n} is not up', file=sys.stderr)
        return 1
    try:
        sid = state.C.notes(f'control{n}.pid').read_text(encoding='utf-8').strip().partition(' ')[2]
    except OSError:
        sid = ''
    was = cached_state(sid).get('title', '')
    try:
        person_name_file(n).write_text(json.dumps({'name': name, 'was': was}) + '\n', encoding='utf-8')
    except OSError:
        pass
    from agent_runner.control_harness import harness_chat
    if harness_chat(n):  # F406f: it takes no /rename
        print(f'control {n} is named "{name}" on the run page and in the TUI')
    elif K.control_type(n, f'/rename {name}'):
        print(f'control {n} is renamed "{name}"')
    else:
        print(f'control {n} is named "{name}" on the run page and in the TUI (it runs in a terminal of its own, so '
              f'the Claude apps keep its name)')
    return 0


# ---- B147: a control session's first message, typed in once Remote Control is up

CONTROL_FIRST = ['']  # the first message control_argv left off the command line, for type_first_later
FIRST_SETTLE = 1.0  # s after the claude.ai/code link shows before the first message is typed in


def first_typed(n: int) -> bool:
    """Can this `control N` type its first message in rather than pass it on the command line? Only under its
    own hidden shim (AGENT_RUNNER_MARKER names `<notes>/control<n>.live`, the FIFO `control<n>.in` beside it; a
    slot's marker is not one), never on Windows."""
    return not plat.WINDOWS and Path(os.environ.get('AGENT_RUNNER_MARKER') or 'x').name == f'control{n}.live'


def first_wait(log_file: Path, since: int, wait: float) -> bool:
    """Wait up to `wait` s for the claude.ai/code link (Remote Control is up) in `log_file` past byte `since`;
    False when it never showed."""
    end = time.monotonic() + wait
    while True:
        try:
            with open(log_file, 'rb') as fh:
                fh.seek(since)
                if SESSION_LINK.search(fh.read().decode('utf-8', 'replace')):
                    return True
        except OSError:
            pass
        if time.monotonic() >= end:
            return False
        time.sleep(0.5)


def type_first(marker: Path, text: str, since: int, wait: float = 0.0) -> bool:
    """Type `text`, a control session's first message, through its hidden shim's FIFO (`<stem>.in` beside
    `marker`) once its log (`<stem>.log`) shows the claude.ai/code link, so the web thread starts with it. With
    no link in `wait` s (CONTROL_LINK_WAIT by default) it is typed anyway: late beats lost."""
    from agent_runner.slots import send_fifo
    first_wait(marker.with_suffix('.log'), since, wait or CONTROL_LINK_WAIT)
    time.sleep(FIRST_SETTLE)  # the TUI takes input a beat after it shows the link
    inbox = marker.with_suffix('.in')
    for _ in range(5):
        if send_fifo(inbox, text):
            return True
        time.sleep(1)
    return False


def type_first_later(text: str) -> None:
    """Before `control N` execs its agent, leave a detached process (double fork, so nothing waits on it) that
    types `text` in once Remote Control is up (`type_first`). POSIX only, as `first_typed`."""
    marker = Path(os.environ['AGENT_RUNNER_MARKER'])
    try:
        since = marker.with_suffix('.log').stat().st_size
    except OSError:
        since = 0
    mark = marker.with_suffix('.first')  # B158: other messages wait for this one (control_takes_input)
    mark.write_text('', encoding='utf-8')
    pid = os.fork()
    if pid:
        os.waitpid(pid, 0)
        return
    try:
        os.setsid()
        if os.fork():  # _exit skips the finally: the mark is the typer's to clear
            os._exit(0)
        null = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):  # off the session's terminal, so nothing it prints lands in the TUI
            os.dup2(null, fd)
        if not type_first(marker, text, since):  # recorded, so a lost first message is not silent
            log(f'{marker.stem}: its first message could not be typed in (no shim read {marker.with_suffix(".in")})')
    finally:
        try:
            mark.unlink(missing_ok=True)
        finally:
            os._exit(0)


# ---- B785: a control session's question about another project, answered after the session closed

ASKED = re.compile(r'\*\* \([^)]*\) Control session \d+ asked the person: "(.*?)" Carry on from their answer ')
ROUTE = ('When the answer is to queue work in another project the question names, run `plan add` in that project\'s '
         'own checkout: the answer allows that one command there')


def says_yes(said: str, question: str, project: str) -> bool:
    """Whether the answer `said` takes, by its name, one of the options in `question`'s closing bracket (the answer
    the person tapped, or `plan confirm` passed); F676: no words of yes or no are read, a reply in words waits. A
    project only the options name must be in the answer."""
    b = re.search(r'\[([^\[\]]+)\](?:\s+https?://\S+)*\s*$', question)
    options = [o.replace('(recommended)', '').strip() for o in re.split(r'\s+/\s+', b[1])] if b else []
    names = re.compile(rf'(?<![\w-]){re.escape(project)}(?![\w-])')
    if not names.search(question[:b.start()] if b else question) and not (names.search(question) and names.search(said)):
        return False
    said = ' '.join(said.split()).strip(' `\'".!')
    return any(o and said.lower() == o.lower() and not _DECLINES.match(o) for o in options)


_DECLINES = re.compile(r'\W*(?:no|not|never|don\W?t|do not|cancel|skip|stop|nothing|none|neither|later|keep|leave|wait|hold)\b', re.I)


def allowed(line: str, project: str) -> bool:
    """Whether the task text `line` is a control session's question that names `project` (its folder's name, as a
    whole word) and the person's last answer to it is a yes (`says_yes`). A change of direction ('do this instead')
    withdraws it."""
    m = ASKED.search(line)
    if not m:
        return False
    from agent_runner.plan import URL
    q = ' '.join(URL.sub('', m[1].split(' — ')[0], count=1).split()).rstrip(' :,;')  # as `plan.asks` reads it
    # with a link of its own in the question, the session's link stays in the noted words
    answers = re.split(rf' — your answer \(DECIDE {re.escape(q)}(?: https?://\S+)?\): ', line[m.end():])
    if len(answers) < 2:
        return False
    said = answers[-1]
    return ' — you said' not in said and says_yes(said.split(' — ')[0], m[1], project)


def may_add(wt: str, mine: Path, here: Path) -> bool:
    """Whether the slot in worktree `wt` of project `mine` may `plan add` in `here`: the task on its branch, as the
    plan of `mine` has it, is `allowed`."""
    from agent_runner import plan as P
    from agent_runner.config import cfg
    r = subprocess.run(['git', 'branch', '--show-current'], cwd=wt, capture_output=True, text=True)
    branch = r.stdout.strip()
    if r.returncode or not branch.startswith('task/'):
        return False
    try:
        return allowed(' '.join(l.strip() for l in P.section(cfg(mine).todo, branch[len('task/'):])), here.name)
    except (SystemExit, OSError):
        return False


# ---- C113: a parsed transcript is kept by (size, mtime); dead per-session notes are pruned

_STATE_CACHE: dict[str, tuple[tuple[int, int], dict]] = {}
_PRUNED_AT = 0.0
NOTE_KEEP_DAYS = 14


def cached_state(sid: str) -> dict:
    """`control_state` of session `sid`'s transcript, parsed again only when the file's size or mtime changed."""
    path = K.transcript(sid) if sid else None
    if not path:
        return {}
    try:
        s = os.stat(path)
    except OSError:
        return {}
    mark = (s.st_size, s.st_mtime_ns)
    hit = _STATE_CACHE.get(path)
    if hit and hit[0] == mark:
        return hit[1]
    st = K.control_state(K.entries(sid, skip_bad=True))
    if len(_STATE_CACHE) > 200:
        _STATE_CACHE.clear()
    _STATE_CACHE[path] = (mark, st)
    return st


def prune_notes(now: float | None = None, every: float = 3600.0, days: int = NOTE_KEEP_DAYS) -> int:
    """Delete `<sid>.login` and `<sid>.model` notes of sessions untouched for `days` days; at most once per
    `every` seconds. Returns how many it removed."""
    global _PRUNED_AT
    now = time.time() if now is None else now
    if state.C is None:  # B1318: no repository loaded (a test, a page snapshot): nothing to prune
        return 0
    if now - _PRUNED_AT < every:
        return 0
    _PRUNED_AT = now
    gone = 0
    if state.C is None:  # B1324: no runner loaded (a snapshot built in a test or a bare view)
        return 0
    try:
        files = [f for pat in ('*.login', '*.model') for f in state.C.notes('').glob(pat)]
    except (OSError, AttributeError):  # B1320: no project loaded (state.C None, as in tests)
        return 0
    for f in files:
        try:
            if now - f.stat().st_mtime > days * 86400:
                f.unlink()
                gone += 1
        except OSError:
            pass
    return gone
