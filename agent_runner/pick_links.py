"""F614: `agent-runner pick-links K7 A,B,C`: a concept page's option links (web /pick, one-use codes)."""
from __future__ import annotations

import argparse
import re
import sys

from agent_runner.config import RUNNER


def cmd_pick_links(argv: list[str], prog: str = f'{RUNNER} pick-links') -> int:
    """One one-use /pick link per option, for a concept page's option buttons; a tap approves that option with no
    AI session. Exit 1, saying so, when the run page has no https address."""
    from agent_runner import web
    from agent_runner.cmds import NO_PICK_HTTPS
    from agent_runner.state import init
    ap = argparse.ArgumentParser(prog=prog, description="Print each option's link for concept ID: tapping it "
                                 'approves that option (a one-use code, not the page token).')
    ap.add_argument('id', help='the concept task id')
    ap.add_argument('options', help='the options, comma-separated: A,B,C')
    a = ap.parse_args(argv)
    if not re.fullmatch(r'[A-Za-z]+\d+[a-z0-9]*', a.id):
        ap.error(f'{a.id!r} is not a task id')
    opts = [o.strip() for o in a.options.split(',') if o.strip()]
    if not opts or not all(web.PICK_OPTION.fullmatch(o) for o in opts):
        ap.error('options are letters or digits, comma-separated: A,B,C')
    init()
    try:  # B1120: these letters are the concept's options: its card lists them, not the page's headings
        from agent_runner import state as S
        from agent_runner.ui_model_concept import declare_options
        declare_options(str(S.C.notes('concepts', f'{a.id}.html')), opts, opts)
    except Exception as e:  # noqa: BLE001 - no notes dir: the links still print
        print(f'{prog}: could not record the options for the pick list: {e}', file=sys.stderr)
    links = web.pick_links(a.id, opts)
    if not links:
        print(f'{prog}: ' + NO_PICK_HTTPS.format(why=web.no_https_why()), file=sys.stderr)
        return 1
    for o, link in zip(opts, links):
        print(f'{o} {link}')
    return 0
