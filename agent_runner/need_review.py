"""F830a: the Needs-you reviewer. A cheap model looks once at each new item under Needs you in this project and gives
a verdict: close it (the runner or an agent can settle it: already fixed, housekeeping, a check runnable here), keep it
as it is, or keep it reworded for a person on a phone (plain words, no task ids or jargon) with clear options, one of
them recommended. Every verdict is logged, one JSON line each, and an item reviewed once is never reviewed again.

The model is a callable `ask(prompt) -> str` (its answer, JSON); `model_ask` is the real one, tests give their own.
Wiring it to every project and the items already waiting is F830b."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Callable

from .plan_question import question_options, with_options

ACTIONS = ('close', 'keep', 'rewrite')
REVIEW_TIMEOUT = 120

PROMPT = """You review one item that waits for a person under "Needs you" in a task runner. The person reads it on a phone.
Item {id} ({kind}): {question}
{detail}
Answer with one JSON object and nothing else:
{{"action": "close" | "keep" | "rewrite",
  "reason": "<one short plain sentence: why>",
  "question": "<for rewrite: the question in plain words, no task ids, file names, code or jargon>",
  "options": [{{"name": "<short answer>", "rec": true|false, "add": true|false}}],
  "open": true|false}}
Close it only when no person is needed: the runner or a coding agent can settle it (already fixed, housekeeping,
a check that can run on this machine). Rewrite when the wording is not plain, or when the options are unclear, have
none recommended, or miss a better one (add it). Exactly one option is recommended when there are options.
The options you send replace the old ones, so send the whole set; only when you send just new options to add to the
old ones, mark each with "add": true.
A DECIDE or question with no answer options is never kept as it is: rewrite it with 2 to 4 options, one recommended,
unless only the person's own words can answer it (a name, a text): then keep it with "open": true.
No two options may mean the same."""

AGAIN = """
Your answer was refused: {why}. Answer once more, with the whole JSON object."""


def log_file() -> Path:
    from .state import C
    return C.notes('need-review.jsonl')


def reviewed(log: Path) -> dict[str, dict]:
    """The verdicts logged so far, by item id (the last one each)."""
    out = {}
    if log.exists():
        for line in log.read_text(encoding='utf-8').splitlines():
            try:
                v = json.loads(line)
            except ValueError:
                continue
            if isinstance(v, dict) and v.get('id'):
                out[v['id']] = v
    return out


def parse_verdict(text: str) -> dict | None:
    """The model's answer `text` as a verdict, None when it holds no usable one (then the item is kept untouched)."""
    v, text = None, text or ''
    for m in re.finditer(r'\{', text):  # the first whole JSON object, whatever follows it
        try:
            v = json.JSONDecoder().raw_decode(text, m.start())[0]
            break
        except ValueError:
            continue
    if not isinstance(v, dict) or v.get('action') not in ACTIONS:
        return None
    opts = [{'name': ' '.join(str(o.get('name', '')).split()), 'rec': bool(o.get('rec')),
             'add': bool(o.get('add'))}
            for o in v.get('options') or [] if isinstance(o, dict) and str(o.get('name', '')).strip()]
    return {'action': v['action'], 'reason': ' '.join(str(v.get('reason') or '').split()),
            'question': ' '.join(str(v.get('question') or '').split()), 'options': opts,
            'open': bool(v.get('open'))}


STOP = {'a', 'an', 'the', 'it', 'this', 'that', 'them', 'one', 'please', 'recommended'}


def option_key(name: str) -> str:
    """B1297c: what option `name` means, for telling apart two that say the same ('Drop it' and 'Drop')."""
    words = re.findall(r'[a-z0-9]+', name.lower())
    return ' '.join(w for w in words if w not in STOP) or ' '.join(words)


def fold_same(opts: list[dict]) -> list[dict]:
    """Options `opts` with each meaning once (the first kept; a recommended one passes its mark on)."""
    out, seen = [], {}
    for o in opts:
        k = option_key(o['name'])
        if k in seen:
            seen[k]['rec'] = seen[k].get('rec') or o.get('rec')
            continue
        seen[k] = dict(o)
        out.append(seen[k])
    return out


def needs_options(item: dict) -> bool:
    """B1297c: whether `item` is a choice (a DECIDE or plain question), so it must not stay without options."""
    q = (item.get('question') or '').lstrip()
    if (item.get('kind') or 'question').lower() in ('confirm', 'blocked') or re.match(r'(CONFIRM|BLOCKED):', q):
        return False
    return True


def refusal(item: dict, v: dict) -> str:
    """Why verdict `v` on `item` is refused ('' when it is fine): a choice left without options, or same options."""
    if v['action'] == 'close':
        return ''
    if len({option_key(o['name']) for o in v['options']}) < len(v['options']):
        return 'two of its options mean the same; send each answer once'
    if needs_options(item) and not v['open'] and not question_options(item.get('question', ''))[1]:
        if v['action'] == 'keep' or not 2 <= len(v['options']) <= 4:
            return ('this question has no answer options; rewrite it with 2 to 4 answer options, one recommended, '
                    'or keep it with "open": true when only the person\'s own words can answer it')
    return ''


def fix_options(opts: list[dict]) -> list[dict]:
    """Options with exactly one recommended: the first marked one, or the first when none is."""
    if not opts:
        return opts
    first = next((i for i, o in enumerate(opts) if o.get('rec')), 0)
    return [{'name': o['name'], 'rec': i == first} for i, o in enumerate(opts)]


def apply_verdict(item: dict, v: dict) -> dict:
    """Item `item` ({'id', 'question', ...}) after verdict `v`: a copy with 'closed' and 'close_reason' for a close,
    its question rewritten (options in the bracket, one recommended) for a rewrite, unchanged for a keep."""
    out = dict(item)
    if v['action'] == 'close':
        out.update(closed=True, close_reason=v['reason'] or 'no person needed')
    elif v['action'] == 'rewrite':
        words, old, links = question_options(item.get('question', ''))
        new = {o['name'].lower() for o in v['options']}
        # B1276: a reworded set replaces the old one; old options stay only when every sent one is marked as added
        adding = v['options'] and all(o.get('add') for o in v['options'])
        kept = [o for o in old if o['name'].lower() not in new] if adding else []
        opts = fix_options(fold_same(kept + v['options'] if v['options'] else old))
        out['question'] = with_options(v['question'] or words, opts, links)
    return out


def model_ask(prompt: str) -> str:
    """The real model: `[models] feed` (Haiku by default), one answer, no tools. '' when it cannot run."""
    import subprocess as sp
    from .state import C
    from .feed import feed_model, feed_on_harness, harness_once
    if feed_on_harness():
        said, _ = harness_once(feed_model(), prompt, C.notes(), REVIEW_TIMEOUT, tools='')
        return said
    from . import plat
    try:
        r = sp.run([plat.exe(C.run['agent']), '-p', prompt, '--model', feed_model(), '--tools', '',
                    '--strict-mcp-config', '--setting-sources', '', '--max-turns', '1'], stdin=sp.DEVNULL,
                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=REVIEW_TIMEOUT)
    except (OSError, sp.SubprocessError):
        return ''
    return r.stdout if r.returncode == 0 else ''


def review_item(item: dict, ask: Callable[[str], str] = model_ask, log: Path | None = None,
                now: float | None = None) -> dict:
    """Review `item` once ({'id', 'question', 'kind'?, 'detail'?}) and return it after the verdict (`apply_verdict`).
    An item already in the log is returned as it is, with no model call.
    Each verdict is logged; a failed review is not, so the item is looked at again next time."""
    log = log or log_file()
    if item['id'] in reviewed(log):
        return item
    prompt = PROMPT.format(id=item['id'], kind=item.get('kind') or 'question', question=item.get('question', ''),
                           detail=item.get('detail') or '')
    try:
        said = ask(prompt)
    except Exception as e:  # noqa: BLE001 - a broken review keeps the item as it is
        said, why = '', str(e)
    else:
        why = ''
    v = parse_verdict(said)
    why_again = refusal(item, v) if v else ''
    if why_again:  # B1297c: asked once more; a second answer is taken as it is (same options folded)
        try:
            v = parse_verdict(ask(prompt + AGAIN.format(why=why_again))) or v
        except Exception:  # noqa: BLE001 - the first verdict stands
            pass
    if v is None:  # a failed review is not logged, so the next look tries again
        import sys
        print(f'need review: no usable verdict for {item["id"]}' + (f' ({why})' if why else ''), file=sys.stderr)
        return item
    out = apply_verdict(item, v)
    entry = {'id': item['id'], 'at': round(now if now is not None else time.time()), 'action': v['action'],
             'reason': v['reason'], 'before': item.get('question', ''), 'after': out.get('question', '')}
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('a', encoding='utf-8') as f:
        f.write(json.dumps(entry) + '\n')
    return out


def review_new(items: list[dict], ask: Callable[[str], str] = model_ask, log: Path | None = None) -> list[dict]:
    """Every item of `items` not reviewed before, reviewed (`review_item`); the rest as they are."""
    return [review_item(i, ask, log) for i in items]
