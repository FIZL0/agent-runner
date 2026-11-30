"""`[run] todo_watch`: TODO comments in the code as a task source (K28 option A, first adapter after GitHub issues).

Off by default. With `todo_watch = true` the run looks, on the `ci_watch` cadence and only with the merge lock
free, for `TODO(agent):` comments in the shared branch (`git grep`), and files one task per comment it has not
seen: its text on the line, naming the file and line, with `files:` that file. A string sets the tag
(`todo_watch = "FIXME(bot)"`). The comment is in this repository, so it is the owner's own text: its task is
filed as trusted. Each comment is filed once (`<notes>/todos.seen`, keyed by file and text, so a comment that
only moves is not filed again); there is nothing to answer back: the comment is gone once its task lands.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from agent_runner.issues import APPROVE, SKEPTICAL, TaskSource, gate_mode, safe_title

TAG = 'TODO(agent)'
LIMIT = 50  # comments read per look


def tag_of(setting) -> str | None:
    """`[run] todo_watch` as the tag to look for: None is off."""
    if setting is True:
        return TAG
    if isinstance(setting, str) and setting.strip() and setting.strip().lower() not in ('false', 'off'):
        return setting.strip()
    return None


def key(item: dict) -> str:
    """What a comment is remembered by: its file and its text, not its line number."""
    return f'{item["file"]}\t{item["text"]}'


def marker(item: dict) -> str:
    return f'TODO comment in {item["file"]}'


def gate_mark(item: dict) -> str:
    """F592: how a held comment is named under "approve": its file and line, none of its words."""
    return f'{marker(item)} line {item["line"]}'


def parse(out: str, tag: str) -> list[dict]:
    """`git grep -n` output as items: {file, line, text}; a tag with no text after it is skipped. Rows split by
    NUL (`git grep -z`) keep a file name with a colon whole."""
    got, keys = [], set()
    pat = re.compile(re.escape(tag) + r'\s*:?\s*(.*)')
    for row in out.splitlines():
        parts = row.split('\0', 2) if '\0' in row else row.split(':', 2)
        if len(parts) < 3 or not parts[1].isdigit():
            continue
        f, n, rest = parts
        m = pat.search(rest)
        if not m:
            continue
        text = re.sub(r'\s*(\*/|-->|#\}|%\})\s*$', '', m.group(1)).strip()
        if not text:
            continue
        item = {'file': f, 'line': int(n), 'text': text}
        if key(item) not in keys:
            keys.add(key(item))
            got.append(item)
    return got


def read_seen(path: Path) -> set[str]:
    try:
        return {l for l in path.read_text(encoding='utf-8').splitlines() if l}
    except OSError:
        return set()


def write_seen(path: Path, seen: set[str]) -> None:
    path.write_text(''.join(f'{s}\n' for s in sorted(seen)), encoding='utf-8')


class TodoComments(TaskSource):
    """TODO comments in the repository's shared branch as a task source."""

    def __init__(self, root: Path, branch: str, tag: str = TAG):
        self.root, self.branch, self.tag = root, branch, tag

    def new_items(self) -> list[dict] | None:
        r = subprocess.run(['git', 'grep', '-n', '-z', '-I', '-F', '-e', self.tag, self.branch, '--'], cwd=self.root,
                           capture_output=True, text=True)
        if r.returncode not in (0, 1):
            return None
        pre = f'{self.branch}:'
        out = '\n'.join(l[len(pre):] if l.startswith(pre) else l for l in r.stdout.splitlines())
        return parse(out, self.tag)

    def file(self, item: dict, trust: str) -> tuple[str, list[str]]:
        where = f'{item["file"]}:{item["line"]}'
        if trust != 'trust':  # F592: approved under "approve", or set "skeptical"
            text = (f'{safe_title(item["text"])} ({marker(item)}, line {item["line"]}). {SKEPTICAL} Remove the '
                    f'{safe_title(self.tag)} comment when done. | files: {item["file"]}')
            long = [f'{where}: {self.tag}: {item["text"]}', '', f'Trust: skeptical. {SKEPTICAL}']
            return text, long
        text = (f'{safe_title(item["text"])} ({marker(item)}, line {item["line"]}). Do it, then remove the '
                f'{safe_title(self.tag)} comment. | files: {item["file"]}')
        long = [f'{where}: {self.tag}: {item["text"]}', '',
                'Written in this repository\'s own code. Remove the comment in the same change.']
        return text, long

    def trust(self, item: dict, mode=None, me: str = '') -> str:
        return 'skeptical' if mode == 'skeptical' else 'trust'  # the repository's own text, unless set


def pending(src: TodoComments, seen: set[str], open_text: str) -> list[dict]:
    """The comments to file now (at most LIMIT a look): not seen, and not already named by an open task
    (its text and marker together, so a short comment does not match an unrelated task)."""
    got = src.new_items() or []
    new = [i for i in got if key(i) not in seen
           and f'{safe_title(i["text"])} ({marker(i)}' not in open_text]
    return new[:LIMIT]


TODOS_AT = [0.0]  # when `watch_todos` last looked


def watch_todos(branch: str, force: bool = False) -> list[str]:
    """`[run] todo_watch`: file one task per new TODO comment, on the `ci_watch` cadence with MERGE free,
    committed in the main checkout as `watch_issues` commits its tasks. The ids filed."""
    import time
    from agent_runner import ci, plan as P
    from agent_runner.state import C, commit_plan, git, log, MERGE, note, plan_rel, ROOT
    tag = tag_of(C.run.get('todo_watch', False))
    if tag is None or C.plan_external or (not force and time.time() - TODOS_AT[0] < ci.CI_POLL):
        return []
    if not MERGE.acquire(blocking=False):
        return []
    filed: list[str] = []
    try:
        TODOS_AT[0] = time.time()
        rel = plan_rel('TODO.md')
        if git('branch', '--show-current').stdout.strip() != branch or \
                git('status', '--porcelain', '--', plan_rel('')).stdout.strip():
            return []
        seen_f = C.notes('todos.seen')
        seen = read_seen(seen_f)
        src = TodoComments(ROOT, branch, tag)
        ls = P.lines(ROOT / rel)
        open_text = '\n'.join(l for l in ls if (m := P.ITEM.match(l)) and m.group(2) != 'x')
        mode = gate_mode(C.run.get('todo_watch_trust'), 'trust')

        def file_one(item: dict, trust: str) -> bool:
            text, long = src.file(item, trust)
            tid = P.add('F', text, todo=ROOT / rel, pri='normal')
            own = plan_rel(f'{P.TASKS}/{tid}.md')
            (ROOT / own).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / own).write_text('\n'.join([f'# {tid} — {marker(item)}', '', *long, '']), encoding='utf-8')
            git('add', '--', own)
            if not commit_plan(f'Plan: {tid}, {marker(item)}', rel, own):
                git('reset', '-q', '--', own)
                git('checkout', '-q', '--', rel)
                (ROOT / own).unlink(missing_ok=True)
                return False  # not filed: the next look tries it again
            seen.add(key(item))
            write_seen(seen_f, seen)
            filed.append(tid)
            note(f'{tid}: filed, {marker(item)}')
            log(f'{tid}: filed, {marker(item)}: {text[:200]}')
            return True
        if mode == APPROVE:  # F592: only its file and line, held until the person answers
            from agent_runner.issues import gates_here
            got = src.new_items()
            if got is None:
                return filed  # not read: an approved comment is not taken for gone
            new = [i for i in got if key(i) not in seen
                   and f'{safe_title(i["text"])} ({marker(i)}' not in open_text][:LIMIT]
            for item in gates_here('todos.gates').look(got, new, key, gate_mark, lambda i: '',
                                                       lambda i: file_one(i, 'skeptical')):
                seen.add(key(item))
                write_seen(seen_f, seen)
            return filed
        for item in pending(src, seen, open_text):
            if not file_one(item, src.trust(item, mode)):
                break
    finally:
        MERGE.release()
    return filed
