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
    from .need_review import reviewed
    before = set(reviewed(log))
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
    after = set(reviewed(log))  # B1277a: then a second look at the ones with news
    for line in relook(root, ask, cmd, c.notes('need-relook.json'), reviewed_ids=after, fresh=after - before):
        say(line)
        lines.append(line)
    return lines


RELOOK_PROMPT = """A task in a task runner waits for a person under "Needs you". Since it was asked, there is news.
Task {tid} ({label}), title: {title}
It asks: {question}
Notes on the task (the newest last):
{notes}
Tasks that landed since (newest first):
{landed}
Do the notes or the landed tasks show that the cause of the ask is gone or the question is answered?
Answer with one JSON object and nothing else:
{{"action": "reopen" | "keep", "reason": "<one short plain sentence naming the note or landed task that settles it>"}}
Say "reopen" only when you are sure; when unsure, say "keep"."""
RELOOK_EVERY = 24 * 3600  # B1277a: landed tasks alone bring a second look at most once a day
LANDED_MOST = 40


def _task_notes(root: Path) -> dict[str, list[str]]:
    """The notes (` — …` parts after the block reason) of each blocked task in project `root`, by task id."""
    from . import plan as P
    from .config import Config
    ls, out = P.lines(Config(root).todo), {}
    for i, line in enumerate(ls):
        m = P.ITEM.match(line)
        if m and not m.group(1) and m.group(2) == '~':
            tail = ls[i + len(P._item_block(ls, i)) - 1]
            at = tail.find('BLOCKED')
            parts = (tail[at:] if at >= 0 else tail).split(' — ')
            out[m.group(3).rstrip('.')] = [p.strip() for p in parts[1:] if p.strip()]
    return out


def _landed(root: Path) -> list[tuple[str, str]]:
    """Every landed task of project `root` as (id, its line's words), newest first (DONE.md keeps the newest on top
    of each section, in file order)."""
    from . import plan as P
    from .config import Config
    out = []
    for line in P.lines(Config(root).done):
        m = P.ITEM.match(line)
        if m and not m.group(1) and m.group(2).lower() == 'x':
            out.append((m.group(3).rstrip('.'), ' '.join(line[m.end():].strip(' *').split())[:300]))
    return out


def relook(root: Path, ask: Callable[[str], str], cmd=plan_cmd, state: Path | None = None,
           now: float | None = None, reviewed_ids=None, fresh=()) -> list[str]:
    """B1277a: look again at each DECIDE or BLOCKED item already reviewed once, when there is news: its
    task got a new note, or tasks landed since its last look and a day has passed. When the notes or those landed
    tasks show the cause is gone or the question answered, reopen the task with the reason noted (never tick it);
    when unsure, or on a broken answer, change nothing. Returns the run.log lines."""
    from .config import Config
    from .need_review import reviewed
    c = Config(root)
    state = state or c.notes('need-relook.json')
    now = time.time() if now is None else now
    try:
        seen = json.loads(state.read_text(encoding='utf-8'))
        seen = seen if isinstance(seen, dict) else {}
    except (OSError, ValueError):
        seen = {}
    looked = reviewed_ids if reviewed_ids is not None else set(reviewed(c.notes('need-review.jsonl')))
    notes, landed, lines = _task_notes(root), _landed(root), []
    landed_ids = [t for t, _ in landed]
    for item in items(root):
        if item['label'] not in ('DECIDE', 'BLOCKED') or item['id'] not in looked:
            continue
        tid, last = item['tid'], seen.get(item['id']) or {}
        mine = notes.get(tid, [])
        nh = hashlib.sha1('\n'.join(mine).encode('utf-8')).hexdigest()[:10]
        known = set(last.get('landed') or [])
        new = [(t, w) for t, w in landed if t not in known and t != tid]
        noted = bool(mine) and nh != last.get('notes')
        if item['id'] in fresh:  # just looked at by the first review: what is there now is no news
            seen[item['id']] = {'notes': nh, 'landed': landed_ids, 'at': round(now), 'action': 'first'}
            continue
        due = new and now - last.get('at', 0) >= RELOOK_EVERY
        if not (noted or due):
            continue
        prompt = RELOOK_PROMPT.format(tid=tid, label=item['label'], title=item['detail'].replace('Task title: ', ''),
                                      question=item['question'], notes='\n'.join(f'- {n}' for n in mine) or '(none)',
                                      landed='\n'.join(f'- {t}: {w}' for t, w in new[:LANDED_MOST]) or '(none)')
        try:
            said = ask(prompt)
        except Exception:  # noqa: BLE001 - a broken look changes nothing and is tried again
            said = ''
        v = _relook_verdict(said)
        if v is None:
            continue
        if v['action'] == 'reopen':
            ok, out = cmd(root, 'unblock', tid, f'reopened by the Needs-you second look: {v["reason"]}')
            lines.append(f'Needs-you review: reopened {tid} ({item["label"]}): {v["reason"]}' if ok else
                         f'Needs-you review: could not reopen {tid}: {out[:200]}')
            if not ok:
                continue  # not recorded, so the next sweep tries again
        seen[item['id']] = {'notes': nh, 'landed': landed_ids, 'at': round(now), 'action': v['action']}
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(seen), encoding='utf-8')
    return lines


def _relook_verdict(text: str) -> dict | None:
    for i, ch in enumerate(text or ''):
        if ch != '{':
            continue
        try:
            v = json.JSONDecoder().raw_decode(text, i)[0]
        except ValueError:
            continue
        if isinstance(v, dict) and v.get('action') in ('reopen', 'keep'):
            reason = ' '.join(str(v.get('reason') or '').split())
            if v['action'] == 'reopen' and not reason:
                return None  # a reopen must say why
            return {'action': v['action'], 'reason': reason}
        return None
    return None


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
