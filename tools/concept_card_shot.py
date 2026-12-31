#!/usr/bin/env python3
"""T284: build a standalone HTML file of a concept's Needs you card (the page's own needTap and CSS) for `run shot`.

Usage: python3 tools/concept_card_shot.py OUT.html
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
from _web import logic_js  # noqa: E402

KINDS = {'K': {'word': 'concept', 'color': 'purple'}, 'F': {'word': 'feature', 'color': 'blue'}}
ROW = {'id': 'F78', 'concept': 'K4', 'label': 'CONCEPT', 'age': '1h', 'ask': 'Pick an option', 'title': 'Dark mode'}


def main(out: str) -> None:
    html = logic_js([['needTap', ROW, KINDS]])[0]
    css = '\n'.join(p.read_text() for p in sorted((ROOT / 'agent_runner' / 'page').glob('*.css')))
    Path(out).write_text(f'<!doctype html><html><head><meta charset="utf-8">'
                         f'<meta name="viewport" content="width=device-width"><style>{css}</style></head>'
                         f'<body><main><div class="card need">{html}</div></main></body></html>')


if __name__ == '__main__':
    main(sys.argv[1])
