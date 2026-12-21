"""App user (F824, concept K56 option B): a task of its own, tagged `(app use)`, whose agent uses the project's real app
like a person would and files what it finds. This module reads the project's `[app_user]` block and writes the pass's
brief; a project with no block (or one missing start, shot or stop) gets no pass."""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

TAG = '(app use)'
TAG_AT = re.compile(r'^\s*(?:- \[.\] \*\*[^*]+\*\*\s*)?(?:\([^)]*\)\s*)*?\(app use\)')
COMMIT = re.compile(r'\b(?:commit|at)\s+([0-9a-f]{7,40})\b')
NEEDED = ('start', 'shot', 'stop')
EVERY = 20       # landed changes between two passes, by default
TOKENS = 400_000  # a pass's token cap, by default
FILED = 5        # tasks a pass files at most (crash, data loss, leak not counted)


def block(raw: dict | None) -> dict | None:
    """The `[app_user]` table of a parsed runner.toml `raw` as settings, or None: no pass."""
    b = (raw or {}).get('app_user')
    if not isinstance(b, dict) or not all(isinstance(b.get(k), str) and b[k].strip() for k in NEEDED):
        return None
    n = lambda k, d: b[k] if isinstance(b.get(k), int) and not isinstance(b.get(k), bool) and b[k] > 0 else d
    off = b.get('off_limits', [])
    return {'start': b['start'].strip(), 'input': (b.get('input') or '').strip(), 'shot': b['shot'].strip(),
            'stop': b['stop'].strip(), 'off_limits': [str(x) for x in off] if isinstance(off, list) else [str(off)],
            'every': n('every', EVERY), 'tokens': n('tokens', TOKENS)}


def read(file: Path) -> dict | None:
    """The `[app_user]` settings of the config file `file`, or None."""
    try:
        return block(tomllib.loads(Path(file).read_text()))
    except (OSError, tomllib.TOMLDecodeError):
        return None


def tagged(text: str) -> bool:
    """Is the task text (or plan line) `text` an app-use pass."""
    return bool(TAG_AT.match(text or ''))


def commit_of(text: str) -> str | None:
    """The commit an app-use task's text names to use, if any."""
    m = COMMIT.search(text or '')
    return m.group(1) if m else None


def brief(cfg: dict, text: str = '') -> str:
    """What the session of an app-use pass is told, from the settings `cfg` and the task's text."""
    c = commit_of(text)
    off = '; '.join(cfg['off_limits']) or 'sending, deleting, real accounts'
    return '\n'.join([
        '## App use',
        'Use the project\'s real app like a person would, closed off from the person\'s desktop.',
        *([f'Use commit {c}: check it out before you start the app.'] if c else []),
        f'- Start: `{cfg["start"]}`', *([f'- Input: `{cfg["input"]}`'] if cfg['input'] else []),
        f'- Screenshot: `{cfg["shot"]}`', f'- Stop and put things back: `{cfg["stop"]}`',
        f'- Off limits: {off}.',
        'Open and look at every screenshot yourself. For each step write what you expected and what you saw; '
        '"the screen changed" is no result.',
        'Back out of everything you open, one cancel at a time: for each thing you open (a search, a popup, a dialog, '
        'a menu, a draft), cancel it once with the one key or click a person would use, empty and with something typed, '
        'in each kind of place where it opens differently, and look at a screenshot before the next key: is it gone, '
        'and does what the app says about its state match what the screen shows. The report lists each opened thing '
        'and how one cancel left it, or that it was not tried.',
        'Try these states and troubles, in this order: first start with nothing set up (no config, no data, no '
        'pairing); the window or viewport wide, narrow or tall, and short; each action with real content (pasted real '
        'text, long names), checked at the far end where it lands and not only the empty case; the other end '
        'restarted or refusing, not only paused, and having forgotten this app (its pairing or session gone). '
        'Before ruling something out as intended, try how a person would reach it without asking for it (no special '
        'key combo or flag).',
        'Judge whether the app is usable, not only whether it works: confusing, cut off, slow or stuck is a finding.',
        'For a finding: reproduce it, read the code for its cause, and skip what the plan already has. File at most '
        f'{FILED} tasks, parked with `--pri later` for the person to pick, unless it is a crash, data loss or a leak.',
        'Keep going while the token cap has room: before the report, try each thing you listed as did not try. '
        'Stop only when that list is empty, the rest cannot be done with the given commands, or the cap is near. '
        'A thing the given commands cannot set up (real clipboard text, a window resize, a second device) is named '
        'in the report as cannot set up, and the pass files a task for the missing command.',
        f'Stop at {cfg["tokens"]:,} tokens. The report says what you tried, what you could not try, and what the pass '
        'cost (`Tokens: <spent> of <cap>`).',
        'Delete screenshots of real accounts after the pass; never commit or quote them.',
    ])
