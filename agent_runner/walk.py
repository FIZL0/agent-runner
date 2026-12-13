"""F194c: the example project's walkthrough in the terminal UI: the steps the page shows (its WALK_STEPS, the one list),
worded for keys. Where the person is, or that they skipped it, is kept in the project's .runner folder.
"""
from __future__ import annotations

import json
from pathlib import Path
from agent_runner import config_settings as CFS

LIST = Path(__file__).with_name('page') / '084-walk.logic.js'
PLACE = {'queue': (3, ''), 'start': (1, 'controls'), 'session': (2, ''), 'needs': (4, ''), 'land': (1, 'log'),
         'chat': (2, ''), 'own': (0, '')}  # the panel a step points at (0 none), and its tab
BACK, NEXT, SKIP = '<', '>', '/'  # the keys; SKIP shows a skipped walkthrough again too


def steps() -> list[dict]:
    """The steps in order, as the page has them."""
    text = LIST.read_text(encoding='utf-8')
    start = text.index('\n[') + 1
    return json.loads(text[start:text.index('\n]\n', start) + 2])


def recording() -> dict:
    """F628: the example project's played-back run (the page's WALK_PLAY): {tasks: {id: title}, events: [...]}."""
    text = LIST.read_text(encoding='utf-8')
    start = text.index('const WALK_PLAY=\n') + len('const WALK_PLAY=\n')
    return json.loads(text[start:text.index('\n;', start)])


def words(s: dict, up: bool = False, working: int = 0, needs: int = 0, landed: int = 0) -> str:
    """What step `s` says in the terminal UI: whether a run is up, and how many tasks are worked on, need the
    person and landed."""
    say = {'start': [s.get('up' if up else 'off'), s.get('keysUp' if up else 'keysOff')],
           'session': [s.get('text'), s.get('keysWorking' if working else 'keysIdle'), '' if up else s.get('noRun')],
           'needs': [s.get('text'), s.get('some' if needs else 'none'), s.get('keys')],
           'land': [s.get('text'), s.get('keys'), '' if landed else s.get('none'), '' if up or landed else s.get('noRun')],
           'own': [s.get('text'), s.get('setup')]}.get(s['id'], [s.get('text'), s.get('keys')])
    return ' '.join(w for w in say if w)


class Walk:
    """Where the person is in the walkthrough: `at` the step's id, `off` skipped or done; kept in `file`."""

    def __init__(self, file: Path):
        self.file, self.steps = file, steps()
        self.ids = [s['id'] for s in self.steps]
        try:
            kept = json.loads(file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            kept = {}
        kept = kept if isinstance(kept, dict) else {}
        self.at = kept.get('at') if kept.get('at') in self.ids else self.ids[0]
        self.off = kept.get('off') is True

    @property
    def i(self) -> int:
        return self.ids.index(self.at)

    @property
    def step(self) -> dict:
        return self.steps[self.i]

    @property
    def last(self) -> bool:
        return self.i == len(self.steps) - 1

    def press(self, k: str) -> bool:
        """Key `k`; False when it is not one of the walkthrough's now. Next on the last step is done."""
        if k == SKIP:
            if not self.off and self.last:
                self.at = self.ids[0]
            self.off = not self.off
        elif self.off or k not in (BACK, NEXT):
            return False
        elif k == NEXT and self.last:
            self.at, self.off = self.ids[0], True
        else:
            self.at = self.ids[min(max(self.i + (1 if k == NEXT else -1), 0), len(self.ids) - 1)]
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps({'at': self.at, 'off': self.off}) + '\n', encoding='utf-8')
        except OSError:  # not kept: the walkthrough still goes on
            pass
        return True


def of(root: Path, notes: Path) -> Walk | None:
    """The walkthrough of the project at `root` (its notes folder: `notes`), None unless it is the example one."""
    try:
        from agent_runner.demo import is_demo
        return Walk(notes / 'walk.json') if is_demo(root) else None
    except Exception:  # noqa: BLE001 - the terminal UI never fails over the walkthrough
        return None


def modes() -> list[dict]:
    """F667: the modes a repo can be for, and the settings each recommends (the page's WALK_MODES, the one list)."""
    text = LIST.read_text(encoding='utf-8')
    start = text.index('const WALK_MODES=\n') + len('const WALK_MODES=\n')
    ms = json.loads(text[start:text.index('\n;', start)])
    if not any(m['mode'] == 'normal' for m in ms):  # F785: normal (F754's default) sets no key of its own here
        at = next((i + 1 for i, m in enumerate(ms) if m['mode'] == 'rapid'), 0)
        ms.insert(at, {'mode': 'normal', 'name': 'Normal', 'for': 'most repos', 'keys': []})
    return ms


def _changed(rec: dict, raw: str):
    """What a person's answer to 'change it to?' means for recommended key `rec`; None when nothing (ask again)."""
    v = rec['value']
    if isinstance(v, bool):
        return not v
    if isinstance(v, dict):
        return {}
    if isinstance(v, int):
        return int(raw) if raw.strip().isdigit() else None
    return raw.strip()


def ask_mode(root: Path, read=input, tty: bool = True, out=print) -> list[str]:
    """F667: at a repo's first setup, ask once what it is for and write [run] mode to runner.toml; then show the
    settings that mode recommends, each with its why. Enter accepts one (the mode sets it); n changes it, written by
    hand, which wins over the mode. A runner.toml that sets [run] mode already is never asked. No terminal: normal,
    the default (F785), is written. The lines to say about it; never fails setup."""
    import tomllib
    from agent_runner import config as CF
    f = Path(root) / 'runner.toml'
    try:
        if not f.exists():
            f.write_text('', encoding='utf-8')
        got = tomllib.loads(f.read_text(encoding='utf-8'))
        got = got.get('agent-runner', got) if isinstance(got.get('agent-runner'), dict) else got
        if 'mode' in got.get('run', {}):
            return []
        ms = modes()
    except (OSError, ValueError) as e:
        return [f'[run] mode not asked: {f.name} does not read ({e}); Settings can set it']
    names = {m['mode']: m for m in ms}
    for m in ms:
        names.setdefault(m['name'].lower()[0], m)
    pick = names[CF.DEFAULT_MODE]
    if tty:
        q = 'What is this repo for? ' + ', '.join(f"{m['name']} ({m['for']})" for m in ms) + f" (Enter: {pick['name']}) "
        try:
            while True:
                a = read(q).strip().lower()
                if not a or a in names:
                    pick = names.get(a, pick)
                    break
                out('Answer ' + ', '.join(m['mode'] for m in ms) + f"; Enter keeps {pick['name']}.")
        except (EOFError, KeyboardInterrupt):
            out()
            tty = False
    writes = [('run', 'mode', pick['mode'])]
    said = []
    for rec in pick['keys']:
        table, key = rec['key'].split('.', 1)
        shown = json.dumps(rec['value'])
        value = None
        if tty:
            try:
                a = read(f"{pick['name']} recommends {rec['key']} = {shown}: {rec['why']} Keep it? [Y/n] ").strip().lower()
                if a in ('n', 'no'):
                    while (value := _changed(rec, '' if isinstance(rec['value'], (bool, dict)) else
                                             read(f"{rec['key']} instead: "))) is None:
                        out('That is not a value it takes.')
            except (EOFError, KeyboardInterrupt):
                out()
                tty = False
        if value is None:
            said.append(f"{rec['key']} = {shown} from the {pick['name']} mode: {rec['why']}")
        else:
            writes.append((table, key, value))
    for table, key, value in writes:
        try:
            CF.write_whole(f, CFS.setting_edit(f.read_bytes(), table, key, value, name=f.name), f.stat().st_mode & 0o777)
        except (OSError, ValueError) as e:
            said.append(f'[{table}] {key} is not written to {f.name}: {e}')
            continue
        shown = str(value).lower() if isinstance(value, bool) else json.dumps(value)
        said.insert(0 if key == 'mode' else len(said), f'[{table}] {key} = {shown} in {f.name}' + (' (set by hand: wins over the mode)' if key != 'mode' else ''))
    try:
        CF._cfg.cache_clear()
    except AttributeError:
        pass
    return said
