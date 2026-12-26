"""F830b: the Needs-you reviewer (F830a, `need_review`) on a whole project, the items already waiting included.

`sweep(root)` reviews each item under Needs you in project `root` not reviewed before: a close reopens its task for an
agent with the reason as its note (`plan unblock`), a rewrite blocks it again with the plain question (`plan block`,
its ask file kept). Plan edits go through the project's own `run plan`, so they lock and commit as any other.
Each verdict is also written to the project's run.log, which the run page shows, so what was filtered is seen there.
Runner Home runs `sweep` on every project it lists (`home.NeedSweep`); a Home on another machine does the same for
its own runners."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable

from .need_review import model_ask, review_item

LABELS = ('DECIDE', 'CONFIRM', 'BLOCKED')  # a concept's approval or a STUCK wait is not the reviewer's to close


def item_id(tid: str, what: str) -> str:
    """The item's review key: its task and its words, so the same task asking a new question is looked at again."""
    return f'{tid}:{hashlib.sha1(what.encode("utf-8")).hexdigest()[:10]}'


def items(root: Path) -> list[dict]:
    """The items waiting on a person in project `root` the reviewer may look at."""
    from . import plan as P
    from .config import Config
    c = Config(root)
    out = []
    for label, tid, _k, what, link, title, _shelved in P.asks(c.todo):
        if label not in LABELS:
            continue
        out.append({'id': item_id(tid, what), 'tid': tid, 'label': label, 'kind': label.lower(),
                    'question': what, 'link': link, 'detail': f'Task title: {title}'})
    return out


def plan_cmd(root: Path, *args: str) -> tuple[bool, str]:
    """`run plan ARGS` in project `root`."""
    from .config import runner_cmd  # T193: an installed package has no `run` beside it; use -m agent_runner
    try:
        r = sp.run([*runner_cmd(), 'plan', *args], cwd=root, capture_output=True, text=True,
                   encoding='utf-8', errors='replace', timeout=120, stdin=sp.DEVNULL)
    except (OSError, sp.SubprocessError) as e:
        return False, str(e)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def _keep_ask(root: Path, tid: str, question: str = ''):
    """Copy task `tid`'s ask file and pictures aside; the returned call puts them back (a re-block clears them),
    with the reworded `question`'s words as its summary and its options in place of the old ones, which the card
    reads before the question's bracket."""
    from .config import Config
    from .plan_question import question_options
    c = Config(root)
    f, d = c.notes('asks', f'{tid}.json'), c.notes('asks', tid)
    keep = Path(tempfile.mkdtemp(prefix='need-sweep-'))
    had_f, had_d = f.exists(), d.is_dir()
    if had_f:
        shutil.copy2(f, keep / 'ask.json')
    if had_d:
        shutil.copytree(d, keep / 'shots')

    def back():
        if had_f:
            try:
                data = json.loads((keep / 'ask.json').read_text(encoding='utf-8'))
            except (OSError, ValueError):
                data = None
            if isinstance(data, dict) and question:
                words, opts, _ = question_options(question)
                if data.get('summary'):
                    data['summary'] = words
                if data.get('options') and opts:
                    data['options'] = opts
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(data), encoding='utf-8')
            else:
                shutil.copy2(keep / 'ask.json', f)
        if had_d and not d.exists():
            shutil.copytree(keep / 'shots', d)
        shutil.rmtree(keep, ignore_errors=True)
    return back


def apply(root: Path, item: dict, out: dict, cmd=plan_cmd) -> str:
    """Carry the reviewed `out` of `item` into project `root`'s plan; the line for run.log, '' when nothing changed."""
    tid = item['tid']
    if out.get('closed'):
        ok, said = cmd(root, 'unblock', tid, f'reopened by the Needs-you review: {out["close_reason"]}')
        return (f'Needs-you review: closed {tid} ({item["label"]}): {out["close_reason"]}' if ok else
                f'Needs-you review: could not close {tid}: {said[:200]}')
    if out.get('question') and out['question'] != item['question']:
        back = _keep_ask(root, tid, out['question'])
        try:
            ok, said = cmd(root, 'block', tid, f'{item["label"]}: {out["question"]}' +
                           (f' {item["link"]}' if item.get('link') else ''))
        finally:
            back()
        return (f'Needs-you review: reworded {tid}: {out["question"]}' if ok else
                f'Needs-you review: could not reword {tid}: {said[:200]}')
    return ''


def sweep(root: Path, ask: Callable[[str], str] = model_ask, cmd=plan_cmd, log: Path | None = None,
          say: Callable[[str], None] | None = None) -> list[str]:
    """Review every item waiting in project `root` (each once, the old ones too) and apply the verdicts.
    Returns the lines written to the project's run.log."""
    from .config import Config
    c = Config(root)
    if ask is model_ask:  # T190: the real model reads the runner's config (state.C), unset in Runner Home
        from . import state
        state.init(root)
    log = log or c.notes('need-review.jsonl')
    say = say or (lambda line: _run_log(c, line))
    lines = []
    from . import need_stale  # F839: stale and superseded asks go first, before the model looks
    for line in need_stale.settle(root, cmd):
        say(line)
        lines.append(line)
    for item in items(root):
        out = review_item(item, ask, log)
        if out is item:
            continue
        if line := apply(root, item, out, cmd):
            say(line)
            lines.append(line)
        if out.get('question') and out['question'] != item['question'] and not out.get('closed'):
            with log.open('a', encoding='utf-8') as f:  # the reworded item is not reviewed again
                f.write(json.dumps({'id': item_id(tid := item['tid'], out['question']), 'at': round(time.time()),
                                    'action': 'keep', 'reason': f'reworded by the review of {tid}'}) + '\n')
    return lines


def _run_log(c, line: str) -> None:
    try:
        with open(c.notes('run.log'), 'a', encoding='utf-8') as f:
            f.write(f'=== {time.strftime("%Y-%m-%dT%H:%M:%S")} {line}\n')
    except OSError:
        pass


def filtered(root: Path, most: int = 50) -> list[dict]:
    """The last `most` closes and rewordings the review made in project `root`, newest first, each with its reason."""
    from .config import Config
    from .need_review import reviewed
    got = [v for v in reviewed(Config(root).notes('need-review.jsonl')).values() if v.get('action') in ('close', 'rewrite')]
    return sorted(got, key=lambda v: -v.get('at', 0))[:most]


if __name__ == '__main__':  # `python3 -m agent_runner.need_review_sweep [ROOT]`
    for ln in sweep(Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()):
        print(ln)
