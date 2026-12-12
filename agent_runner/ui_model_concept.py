"""C56: concept details: the options page of a concept item, read for its options and framed on its card.

A module of its own (C79b): it reads the other `ui_model` parts as `U.name`; `ui_model` re-exports its names."""

from __future__ import annotations

from agent_runner.ui_model_controls import ACTIONS
from html.parser import HTMLParser
from agent_runner.ui_model_lazy import U

from agent_runner import state as S
from pathlib import Path
import json
import os
import re


class _Copy(HTMLParser):
    """A K copy's page as blocks: (level, text), level 1-4 for a heading (an element of class t, ttl or title
    counts as a level 3 one), 0 for a paragraph; scripts and styles left out."""
    HEADS = {'h1': 1, 'h2': 2, 'h3': 3, 'h4': 4}
    BLOCKS = {'p', 'li', 'div', 'section', 'pre', 'td', 'th', 'blockquote', 'tr', 'br', 'ul', 'ol', 'table',
              'article', 'header', 'footer', 'main'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: list[tuple[int, str]] = []
        self.buf: list[str] = []
        self.stack: list[tuple[str, int]] = []  # open elements that make a heading
        self.skip = 0
        self.caps: set[int] = set()  # B1032: indexes of blocks that are captions (class cap/caption, figcaption)
        self.capstack: list[str] = []

    def flush(self):
        text = ' '.join(''.join(self.buf).split())
        self.buf = []
        if text:
            if self.capstack:
                self.caps.add(len(self.blocks))
            self.blocks.append((self.stack[-1][1] if self.stack else 0, text))

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'title', 'head'):
            self.skip += 1
            return
        cls = set((dict(attrs).get('class') or '').split())
        level = self.HEADS.get(tag) or (3 if cls & {'t', 'ttl', 'title'} else 0)
        if level or tag in self.BLOCKS:
            self.flush()
        if level:
            self.stack.append((tag, level))
        if tag == 'figcaption' or cls & {'cap', 'caption'}:
            self.flush()
            self.capstack.append(tag)

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'title', 'head'):
            self.skip = max(0, self.skip - 1)
            return
        if tag in self.HEADS or tag in self.BLOCKS:
            self.flush()
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
        if self.capstack and self.capstack[-1] == tag:
            self.flush()
            self.capstack.pop()

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data)


OPTION_HEAD = re.compile(r'(?:option\s+)?[A-Z]{1,2}\s*[·:.)\-–—]\s*\S', re.I)  # F605: "A · Name", "Option B: Name"
NOT_OPTION = re.compile(r'(?:today|before|after|now|side by side|comparison|compare|summary|the options|options|'
                        r'recommend(?:ation|ed)?|why|how|what|notes?)\b\s*(?:\([^)]*\))?\s*(?::.*)?$', re.I)  # F605: page headings

PAGE_HEAD = re.compile(r'(?:what each|in every option|more that could|pick one|choose|how to pick)\b', re.I)  # B1032


def option_letter(name: str) -> str:
    """F605: the letter a lettered option heading starts with ('B' for 'Option B: Race'), '' for none."""
    m = re.match(r'(?:option\s+)?([A-Z]{1,2})\s*[·:.)\-–—]\s*\S', name or '', re.I)
    return m.group(1).upper() if m else ''


def concept_page(html: str) -> dict:
    """F76 (C33: here, the one place the terminal UI and the run page both read): a concept's K copy as {'title',
    'intro': [paragraphs], 'options': [{'name', 'body': [...], 'rec'}]}: the options are its headings one level
    below the title's (the first heading), each with what follows it; 'rec' marks the one whose heading says it
    is recommended."""
    p = _Copy()
    try:
        p.feed(html or '')
        p.close()
    except Exception:  # noqa: BLE001 - a broken page shows what parsed
        pass
    p.flush()
    blocks = p.blocks
    caps = [i for i in sorted(p.caps) if OPTION_HEAD.match(blocks[i][1])]
    if len(caps) >= 2:  # B1032: lettered captions ("A · Name") are the options; the page's h2s are not
        options = []
        for n, i in enumerate(caps):
            end = caps[n + 1] if n + 1 < len(caps) else len(blocks)
            end = next((j for j in range(i + 1, end) if blocks[j][0]), end)  # a page heading ends the option
            name = blocks[i][1]
            body = [t for lv, t in blocks[i + 1:end] if not lv]
            options.append({'name': name, 'body': body, 'rec': 'recommend' in name.lower() or '★' in name})
        head = [t for lv, t in blocks if lv]
        title = head[0] if head else ''
        return {'title': title, 'intro': [t for _, t in blocks[:caps[0]] if t != title], 'options': options}
    heads = [i for i, (lv, _) in enumerate(blocks) if lv]
    title, start = '', 0
    if heads and blocks[heads[0]][0] == min(blocks[i][0] for i in heads):
        title, start = blocks[heads[0]][1], heads[0] + 1
    rest = blocks[start:]
    levels = sorted({lv for lv, _ in rest if lv})
    opt_level = levels[0] if levels else 0
    # F605: lettered headings ("A · Team up", "Option B: …") are the options where the page has two or more;
    # else the headings one level down, but never a page heading such as Today, Side by side or Recommendation
    lettered = [lv for lv, t in rest if lv and OPTION_HEAD.match(t)]
    if len(lettered) >= 2:
        opt_level = min(lettered)
    intro, options, inside = [], [], False
    for lv, text in rest:
        if opt_level and lv and lv <= opt_level:
            inside = (OPTION_HEAD.match(text) if len(lettered) >= 2
                      else not (NOT_OPTION.match(text) or PAGE_HEAD.match(text))) and lv == opt_level
            if inside:
                options.append({'name': text, 'body': [], 'rec': 'recommend' in text.lower()})
            elif not options:
                intro.append(text)
        elif options and inside:
            options[-1]['body'].append(text)
        else:
            intro.append(text)
    for o in options:
        o['rec'] = o['rec'] or '★' in o['name']
    if options and not any(o['rec'] for o in options):  # F605: "Recommendation: B" names it by its letter
        for _, text in rest:
            if (m := re.match(r'recommend(?:ation|ed)?\s*[:·-]?\s*(?:option\s+)?([A-Z]{1,2})\b', text, re.I)):
                for o in options:
                    if option_letter(o['name']) == m.group(1).upper():
                        o['rec'] = True
                break
    return {'title': title, 'intro': intro, 'options': options}


_OPTIONS: dict[str, tuple[float, list]] = {}  # a concept copy's path: (its mtime, its options)

PICK_HREF = re.compile(r'/pick\?(?:[^"\'#]*&)?o=([A-Za-z0-9]{1,8})(?:[&#]|$)')  # B1120: a pick-links button's href
REC_MARK = re.compile(r'\s*[(\[—–-]*\s*recommended\s*[)\]]?\s*$|\s*★\s*', re.I)


class _Picks(HTMLParser):
    """B1120: a concept page's pick buttons (links to /pick?…&o=A that pick-links made) as [(option, label)]."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.picks: list[tuple[str, str]] = []
        self.at: str | None = None
        self.buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a' and (m := PICK_HREF.search(dict(attrs).get('href') or '')):
            self.at, self.buf = m.group(1), []

    def handle_endtag(self, tag):
        if tag == 'a' and self.at is not None:
            label = ' '.join(''.join(self.buf).split())
            if not any(o == self.at for o, _ in self.picks):
                self.picks.append((self.at, label))
            self.at = None

    def handle_data(self, data):
        if self.at is not None:
            self.buf.append(data)


def page_picks(html: str) -> list[dict]:
    """B1120: the options a concept page's own pick buttons offer: [{'name', 'rec', 'letter'}], the name the
    button's label ('Use set A (recommended)' is named 'Use set A'); [] for a page with none."""
    p = _Picks()
    try:
        p.feed(html or '')
        p.close()
    except Exception:  # noqa: BLE001 - a broken page shows what parsed
        pass
    return [{'name': REC_MARK.sub('', label).strip() or f'Option {o.upper()}', 'rec': bool(REC_MARK.search(label)),
             'letter': o.upper()} for o, label in p.picks]


def declared_file(path: str) -> Path:
    """B1120: where a concept's declared options are kept, beside its page copy: <ID>.options.json."""
    p = Path(path)
    return p.with_name(f'{p.stem}.options.json')


def declare_options(path: str, names: list[str], letters: list[str] | None = None) -> list[dict]:
    """B1120: keep concept options the filer declared (`plan concept --options`, `pick-links`) beside the copy at
    `path`: each name as given ('Set A (recommended)' marks it recommended); `letters` are the pick links' options.
    Names already declared for those letters are kept when `names` are bare letters."""
    letters = letters or [chr(65 + j) if j < 26 else str(j + 1) for j in range(len(names))]
    old = {o.get('letter'): o for o in declared(path)}
    opts = []
    for name, letter in zip(names, letters):
        name = str(name).strip()
        bare = name.upper() == letter.upper()
        got = old.get(letter.upper()) if bare else None
        opts.append(got or {'name': '' if bare else REC_MARK.sub('', name).strip(),
                            'rec': bool(REC_MARK.search(name)), 'letter': letter.upper()})
    f = declared_file(path)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(opts) + '\n', encoding='utf-8')
    return opts


def declared(path: str) -> list[dict]:
    """B1120: a concept's declared options ([{'name', 'rec', 'letter'}], name '' when only its letter is known)."""
    if not path:
        return []
    try:
        got = json.loads(declared_file(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    return [{'name': str(o.get('name') or ''), 'rec': bool(o.get('rec')), 'letter': str(o.get('letter') or '').upper()}
            for o in got if isinstance(o, dict)] if isinstance(got, list) else []


def concept_options(path: str) -> list[dict]:
    """F79: a concept's options, from its local page copy (`concept_page`): [{'name', 'rec'}]; [] for no copy.
    B1120: options the filer declared, or the page's own pick buttons, come first: the page's headings are only
    read for a concept with neither ('letter' then names the pick link's option, when known)."""
    if not path:
        return []
    try:
        if not os.path.isfile(path):  # B1120: options declared before (or without) a page copy
            return [dict(o, name=o['name'] or f'Option {o["letter"]}', line='') for o in declared(path)]
        mt = os.path.getmtime(path)
        side = declared_file(path)
        smt = os.path.getmtime(side) if side.is_file() else 0.0
        if (hit := _OPTIONS.get(path)) and hit[0] == (mt, smt):
            return hit[1]
        html = Path(path).read_text(encoding='utf-8', errors='replace')
        said, picks = declared(path), page_picks(html)
        if said:
            by = {p['letter']: p for p in picks}
            opts = [{'name': o['name'] or (by.get(o['letter']) or {}).get('name') or f'Option {o["letter"]}',
                     'rec': o['rec'] or bool((by.get(o['letter']) or {}).get('rec')), 'line': '', 'letter': o['letter']}
                    for o in said]
        elif picks:
            opts = [dict(p, line='') for p in picks]
        else:
            opts = [{'name': o['name'], 'rec': o['rec'], 'line': (o['body'] or [''])[0][:200]}
                    for o in concept_page(html)['options']]
    except OSError:
        return []
    _OPTIONS[path] = ((mt, smt), opts)
    return opts


def concept_frame(row: dict) -> str:
    """F463: the run page's own copy of a concept item's options page ('concept/<K id>', served by web.py), for
    its Needs you card to show framed; '' for no concept, or a concept with no local copy. B1018, B1029: any other
    item (DECIDE, CONFIRM, BLOCKED...) whose url points at a page with a local copy frames that copy (`decide_frame`)."""
    if row.get('label') != 'CONCEPT':
        return decide_frame(row)
    k = row.get('concept') or row.get('id') or ''
    if k and (row.get('copy') or U.concept_copy(k)):
        return f'concept/{k}'
    return decide_frame(row)  # B1040: no copy under its K id: the copy its url (or words) points at


def concept_page_link(row: dict) -> dict:
    """B1062: a concept item with no frame (no kept copy, e.g. filed before F719): its https page as `pagelink`,
    from its url or its words ('waiting for your OK on <url>'); with neither, `nopage` so its card offers to ask a
    chat to republish the page instead of showing nothing. {} for a framed item or one that is no concept."""
    if row.get('label') != 'CONCEPT' or row.get('frame'):
        return {}
    url = (row.get('url') or '').strip()
    if not re.match(r'https?://\S', url):
        m = re.search(r'https?://\S+', ' '.join(str(row.get(k) or '') for k in ('what', 'title', 'text')))
        url = m.group(0).rstrip('.,;)') if m else ''
    return {'pagelink': url} if url else {'nopage': True}


PAGE_URL = re.compile(r'(?:https?://\S+|/concept/[A-Za-z]+\d+\w*)')


ARTIFACT = re.compile(r'^https?://claude\.ai/(?:code/|public/)?artifacts?/([A-Za-z0-9_-]+)')


def page_key(url: str) -> str:
    """B1044a: what names the page `url` opens: claude.ai/artifact/X, /code/artifact/X and /public/artifacts/X are one page."""
    m = ARTIFACT.match(url)
    return f'artifact:{m[1]}' if m else url


def decide_frame(row: dict) -> str:
    """F569: an item whose url is a page publish-page put up: 'concept/<ID>' of its local copy
    (<notes>/concepts/<ID>.html, its own id's, or the one whose <ID>.url holds the same URL); '' for none.
    B1029: a url whose path ends in /concept/<ID> (the run page's own link, as <ID>.url may hold it) is that copy;
    with no url, the first such url in its words ('waiting for your OK on <url>')."""
    url = (row.get('url') or '').strip()
    if not url:
        m = PAGE_URL.search(row.get('what') or '')
        url = m.group(0).rstrip('.,;)') if m else ''
    if not (url.startswith('http') or url.startswith('/concept/')):
        return ''
    tid = row.get('id') or ''
    tail = re.search(r'/concept/([A-Za-z]+\d+\w*)/?(?:[?#].*)?$', url)
    try:
        d = S.C.notes('concepts', 'x').parent
        if tail and (d / f'{tail.group(1)}.html').is_file():
            return f'concept/{tail.group(1)}'
        for u in ([d / f'{tid}.url'] if tid else []) + sorted(d.glob('*.url')):
            if (u.is_file() and page_key(u.read_text(encoding='utf-8').strip()) == page_key(url) and U.CONCEPT_ID.fullmatch(u.stem)
                    and (d / f'{u.stem}.html').is_file()):
                return f'concept/{u.stem}'
    except Exception:  # noqa: BLE001 - no notes dir: no frame
        return ''
    return ''


def concept_opened(concept: str = '', version: str = '') -> dict:
    """F197a: concept `concept`'s details popup was opened showing `version` (its row's): New and Updated clear for
    every device, up to that version (`concept_news.opened`)."""
    if not S.C or not U.CONCEPT_ID.fullmatch(concept or '') or not isinstance(version, str) or len(version) > 80:
        return {'ok': False, 'code': 2, 'out': f'concept_opened: a concept and its version; not {concept!r}', 'argv': []}
    from agent_runner import concept_news
    concept_news.opened(S.C, concept, version)
    return {'ok': True, 'code': 0, 'out': '', 'argv': []}


ACTIONS['concept_opened'] = concept_opened
